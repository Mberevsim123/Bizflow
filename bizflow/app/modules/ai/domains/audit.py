"""Audit specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.service import AuditService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


MAX_LIMIT = 100


class AuditLogSearchInput(BaseModel):
    """Schema for audit log inspection."""

    action: AuditAction | None = None
    entity_type: AuditEntityType | None = None
    entity_id: UUID | None = None
    target_user_id: UUID | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    limit: int = Field(20, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_date_range(self) -> AuditLogSearchInput:
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid audit tool arguments: {exc}") from exc


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _audit_log_summary(log: Any) -> dict[str, Any]:
    created_at = getattr(log, "created_at", None)
    return {
        "id": str(log.id),
        "action": _enum_value(getattr(log, "action", None)),
        "entity_type": _enum_value(getattr(log, "entity_type", None)),
        "entity_id": _uuid(getattr(log, "entity_id", None)),
        "actor_id": _uuid(getattr(log, "user_id", None))
        or _uuid(getattr(log, "actor_id", None)),
        "timestamp": created_at.isoformat() if created_at else None,
        "ip_address": getattr(log, "ip_address", None),
    }


class SearchAuditLogsTool(BaseBizFlowTool):
    """Search tenant operational audit logs for compliance officers."""

    name = "search_audit_logs"
    description = "Queries tenant security and operational audit logs by action, actor, entity, and date range."
    category = ToolCategory.ADMIN
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = False
    required_permission = "audit.log.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return AuditLogSearchInput.model_json_schema()

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(AuditLogSearchInput, arguments)
        filters = params.model_dump(exclude={"limit"}, exclude_none=True)
        logs = await AuditService(db).get_audit_logs(
            organization_id=ctx.organization_id,
            limit=params.limit,
            **filters,
        )
        return {
            "count": len(logs),
            "logs": [_audit_log_summary(log) for log in logs],
            "grounding": {
                "source": "AuditService.get_audit_logs",
                "limitations": [
                    "Results are limited to returned tenant audit records.",
                    "Missing records are not proof that an action did not occur.",
                ],
            },
        }


tool_registry.register(SearchAuditLogsTool())
