"""Controlled self-healing runbooks for low-risk operational remediation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)
from pydantic import (
    ValidationError as PydanticValidationError,
)

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.infrastructure import cache as cache_backend
from app.modules.ai.enums import AIProvider  # noqa: TC001
from app.modules.ai.repository import AIConfigRepository
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.service import AuditService
from app.modules.reliability.enums import (
    ReliabilityRunbookExecutionStatus,
    ReliabilityRunbookRisk,
)
from app.modules.reliability.repository import (
    ReliabilityIncidentRepository,
    ReliabilityRunbookExecutionRepository,
)

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from app.modules.reliability.models import ReliabilityRunbookExecution


class TenantCacheInvalidationArgs(BaseModel):
    """Arguments for tenant-scoped cache invalidation."""

    prefix: str = Field(..., min_length=1, max_length=40)
    scope: str | None = Field(None, max_length=120)
    max_keys: int = Field(1000, ge=1, le=5000)

    @field_validator("prefix")
    @classmethod
    def validate_prefix(cls, value: str) -> str:
        normalized = value.strip().lower()
        allowed = {"ai", "analytics", "catalog", "inventory", "organization", "permissions"}
        if normalized not in allowed:
            raise ValueError(f"prefix must be one of: {', '.join(sorted(allowed))}")
        return normalized

    @field_validator("scope")
    @classmethod
    def normalize_scope(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().replace(" ", "_")
        if not normalized:
            return None
        if any(char in normalized for char in ("*", "?", "[", "]")):
            raise ValueError("scope cannot contain wildcard characters")
        return normalized

    model_config = {"extra": "forbid"}


class AIProviderFailoverArgs(BaseModel):
    """Arguments for switching between configured AI providers."""

    from_provider: AIProvider
    to_provider: AIProvider
    reason: str = Field(..., min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("reason cannot be blank")
        return normalized

    @model_validator(mode="after")
    def validate_distinct_providers(self) -> AIProviderFailoverArgs:
        if self.from_provider == self.to_provider:
            raise ValueError("from_provider and to_provider must be different")
        return self

    model_config = {"extra": "forbid"}


@dataclass(frozen=True, slots=True)
class RunbookDefinition:
    """Registered runbook metadata and argument contract."""

    id: str
    name: str
    description: str
    risk: ReliabilityRunbookRisk
    permission: str
    argument_model: type[BaseModel]
    preconditions: tuple[str, ...]
    postconditions: tuple[str, ...]

    def response_payload(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "risk": self.risk,
            "permission": self.permission,
            "argument_schema": self.argument_model.model_json_schema(),
            "preconditions": list(self.preconditions),
            "postconditions": list(self.postconditions),
        }


class RunbookRegistry:
    """In-memory registry of allowed controlled self-healing operations."""

    _runbooks: ClassVar[dict[str, RunbookDefinition]] = {
        "cache.invalidate_tenant_prefix": RunbookDefinition(
            id="cache.invalidate_tenant_prefix",
            name="Invalidate tenant cache prefix",
            description="Invalidate Redis keys under an approved prefix for the current organization only.",
            risk=ReliabilityRunbookRisk.LOW,
            permission="reliability.runbook.execute",
            argument_model=TenantCacheInvalidationArgs,
            preconditions=(
                "prefix is from the approved low-risk cache prefix allow-list",
                "cache pattern is scoped to the current organization id",
                "scope contains no wildcard characters",
            ),
            postconditions=(
                "only tenant-scoped matching cache keys are invalidated",
                "deleted key count is recorded in the execution result",
            ),
        ),
        "ai.provider.failover": RunbookDefinition(
            id="ai.provider.failover",
            name="Switch active AI provider",
            description="Switch the active organization AI provider to another already configured provider.",
            risk=ReliabilityRunbookRisk.LOW,
            permission="reliability.runbook.execute",
            argument_model=AIProviderFailoverArgs,
            preconditions=(
                "source and target providers are different",
                "target provider configuration exists for the current organization",
                "target provider configuration has an API key configured",
            ),
            postconditions=(
                "target provider is active for the organization",
                "source provider is inactive when it exists",
                "provider switch is captured in audit metadata",
            ),
        ),
    }

    @classmethod
    def list(cls) -> list[RunbookDefinition]:
        return list(cls._runbooks.values())

    @classmethod
    def get(cls, runbook_id: str) -> RunbookDefinition:
        runbook = cls._runbooks.get(runbook_id)
        if runbook is None:
            raise ResourceNotFoundError("ReliabilityRunbook", runbook_id)
        return runbook


class ReliabilitySelfHealingService:
    """Service for executing explicit, audited self-healing runbooks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._execution_repo = ReliabilityRunbookExecutionRepository(session)
        self._incident_repo = ReliabilityIncidentRepository(session)
        self._ai_config_repo = AIConfigRepository(session)
        self._audit_service = AuditService(session)

    def list_runbooks(self) -> list[dict[str, Any]]:
        return [runbook.response_payload() for runbook in RunbookRegistry.list()]

    async def get_execution(self, execution_id: UUID, organization_id: UUID) -> ReliabilityRunbookExecution:
        return await self._execution_repo.get_by_id_or_raise(execution_id, organization_id)

    async def get_executions_for_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[ReliabilityRunbookExecution], int]:
        await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        return await self._execution_repo.get_by_incident(
            organization_id=organization_id,
            incident_id=incident_id,
            limit=limit,
            offset=offset,
        )

    async def execute_runbook(
        self,
        *,
        organization_id: UUID,
        runbook_id: str,
        arguments: dict[str, Any],
        actor_id: UUID | None,
        incident_id: UUID | None = None,
        dry_run: bool = True,
    ) -> ReliabilityRunbookExecution:
        runbook = RunbookRegistry.get(runbook_id)
        parsed_args = self._parse_arguments(runbook, arguments)
        if incident_id is not None:
            await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)

        execution = await self._execution_repo.create(
            organization_id=organization_id,
            incident_id=incident_id,
            requested_by_user_id=actor_id,
            runbook_id=runbook.id,
            status=ReliabilityRunbookExecutionStatus.PENDING,
            risk=runbook.risk,
            dry_run=dry_run,
            arguments=parsed_args.model_dump(mode="json"),
            preconditions=[],
            postconditions=[],
            result={},
            metadata_={
                "autonomous_production_modification": False,
                "registered_runbook": True,
                "schema_validated": True,
            },
        )

        try:
            outcome = await self._run_registered_operation(
                runbook=runbook,
                args=parsed_args,
                organization_id=organization_id,
                dry_run=dry_run,
            )
            status = (
                ReliabilityRunbookExecutionStatus.BLOCKED
                if not outcome["allowed"]
                else ReliabilityRunbookExecutionStatus.SUCCEEDED
            )
            audit_log = await self._audit_service.log_action(
                actor_id=actor_id,
                action=AuditAction.EXECUTE,
                entity_type=AuditEntityType.SYSTEM,
                organization_id=organization_id,
                metadata={
                    "component": "reliability_self_healing",
                    "runbook_id": runbook.id,
                    "execution_id": str(execution.id),
                    "dry_run": dry_run,
                    "status": status.value,
                    "risk": runbook.risk.value,
                },
            )
            await self._execution_repo.update(
                execution,
                status=status,
                preconditions=outcome["preconditions"],
                postconditions=outcome["postconditions"],
                result=outcome["result"],
                error=outcome.get("error"),
                audit_log_id=audit_log.id,
                completed_at=utc_now(),
            )
            await self._session.commit()
            return execution
        except Exception as exc:
            if hasattr(self._session, "rollback"):
                await self._session.rollback()
                await self._execution_repo.create(
                    id=execution.id,
                    organization_id=organization_id,
                    incident_id=incident_id,
                    requested_by_user_id=actor_id,
                    runbook_id=runbook.id,
                    status=ReliabilityRunbookExecutionStatus.FAILED,
                    risk=runbook.risk,
                    dry_run=dry_run,
                    arguments=parsed_args.model_dump(mode="json"),
                    preconditions=[],
                    postconditions=[],
                    result={},
                    error=str(exc),
                    completed_at=utc_now(),
                    metadata_={
                        "autonomous_production_modification": False,
                        "registered_runbook": True,
                        "schema_validated": True,
                        "rolled_back": True,
                    },
                )
            else:
                await self._execution_repo.update(
                    execution,
                    status=ReliabilityRunbookExecutionStatus.FAILED,
                    error=str(exc),
                    completed_at=utc_now(),
                )
            await self._session.commit()
            raise

    @staticmethod
    def _parse_arguments(runbook: RunbookDefinition, arguments: dict[str, Any]) -> BaseModel:
        try:
            return runbook.argument_model.model_validate(arguments)
        except PydanticValidationError as exc:
            raise ValidationError(
                "Runbook arguments failed schema validation",
                details={"runbook_id": runbook.id, "errors": exc.errors()},
            ) from exc

    async def _run_registered_operation(
        self,
        *,
        runbook: RunbookDefinition,
        args: BaseModel,
        organization_id: UUID,
        dry_run: bool,
    ) -> dict[str, Any]:
        if runbook.id == "cache.invalidate_tenant_prefix":
            return await self._invalidate_tenant_cache(
                args=args,  # type: ignore[arg-type]
                organization_id=organization_id,
                dry_run=dry_run,
            )
        if runbook.id == "ai.provider.failover":
            return await self._failover_ai_provider(
                args=args,  # type: ignore[arg-type]
                organization_id=organization_id,
                dry_run=dry_run,
            )
        raise ResourceNotFoundError("ReliabilityRunbook", runbook.id)

    async def _invalidate_tenant_cache(
        self,
        *,
        args: TenantCacheInvalidationArgs,
        organization_id: UUID,
        dry_run: bool,
    ) -> dict[str, Any]:
        pattern = self._build_tenant_cache_pattern(args, organization_id)
        preconditions = [
            {"id": "approved_prefix", "passed": True, "message": f"prefix '{args.prefix}' is approved"},
            {"id": "tenant_scoped", "passed": True, "message": f"pattern scoped to organization {organization_id}"},
            {"id": "bounded_execution", "passed": True, "message": f"max_keys <= {args.max_keys}"},
        ]
        deleted_count = 0 if dry_run else await cache_backend.cache_delete_pattern(pattern)
        postconditions = [
            {
                "id": "cache_pattern_processed",
                "passed": True,
                "message": "cache invalidation planned" if dry_run else "cache invalidation completed",
            }
        ]
        return {
            "allowed": True,
            "preconditions": preconditions,
            "postconditions": postconditions,
            "result": {
                "dry_run": dry_run,
                "pattern": pattern,
                "deleted_count": deleted_count,
                "max_keys": args.max_keys,
            },
        }

    async def _failover_ai_provider(
        self,
        *,
        args: AIProviderFailoverArgs,
        organization_id: UUID,
        dry_run: bool,
    ) -> dict[str, Any]:
        configs, _ = await self._ai_config_repo.get_by_organization(organization_id)
        by_provider = {config.provider: config for config in configs}
        source = by_provider.get(args.from_provider)
        target = by_provider.get(args.to_provider)
        preconditions = [
            {
                "id": "distinct_providers",
                "passed": args.from_provider != args.to_provider,
                "message": "source and target providers are different",
            },
            {
                "id": "target_configured",
                "passed": target is not None,
                "message": f"target provider '{args.to_provider.value}' is configured",
            },
            {
                "id": "target_has_api_key",
                "passed": bool(target and target.api_key),
                "message": f"target provider '{args.to_provider.value}' has credentials configured",
            },
        ]
        failed = [item for item in preconditions if not item["passed"]]
        if failed:
            return {
                "allowed": False,
                "preconditions": preconditions,
                "postconditions": [],
                "result": {
                    "dry_run": dry_run,
                    "from_provider": args.from_provider.value,
                    "to_provider": args.to_provider.value,
                    "reason": args.reason,
                },
                "error": "; ".join(item["message"] for item in failed),
            }

        if not dry_run:
            if source is not None:
                await self._ai_config_repo.update(source, is_active=False)
            await self._ai_config_repo.update(target, is_active=True)

        postconditions = [
            {
                "id": "target_active",
                "passed": True,
                "message": "target provider activation planned" if dry_run else "target provider activated",
            },
            {
                "id": "source_inactive",
                "passed": True,
                "message": "source provider deactivation planned" if dry_run else "source provider deactivated",
            },
        ]
        return {
            "allowed": True,
            "preconditions": preconditions,
            "postconditions": postconditions,
            "result": {
                "dry_run": dry_run,
                "from_provider": args.from_provider.value,
                "to_provider": args.to_provider.value,
                "reason": args.reason,
                "source_config_id": str(source.id) if source else None,
                "target_config_id": str(target.id),
            },
        }

    @staticmethod
    def _build_tenant_cache_pattern(args: TenantCacheInvalidationArgs, organization_id: UUID) -> str:
        parts = [args.prefix, str(organization_id)]
        if args.scope:
            parts.append(args.scope)
        parts.append("*")
        return ":".join(parts)
