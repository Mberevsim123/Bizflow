from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.ai.enums import AIProvider
from app.modules.reliability.enums import ReliabilityRunbookExecutionStatus, ReliabilityRunbookRisk
from app.modules.reliability.self_healing import ReliabilitySelfHealingService


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeExecutionRepository:
    def __init__(self) -> None:
        self.executions = []

    async def create(self, **kwargs):
        execution = SimpleNamespace(id=uuid4(), created_at=utc_now(), completed_at=None, **kwargs)
        self.executions.append(execution)
        return execution

    async def update(self, execution, **kwargs):
        for key, value in kwargs.items():
            setattr(execution, key, value)
        return execution

    async def get_by_id_or_raise(self, execution_id: UUID, organization_id: UUID | None = None):
        for execution in self.executions:
            if execution.id == execution_id and (organization_id is None or execution.organization_id == organization_id):
                return execution
        raise ResourceNotFoundError("ReliabilityRunbookExecution", str(execution_id))

    async def get_by_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ):
        executions = [
            execution
            for execution in self.executions
            if execution.organization_id == organization_id and execution.incident_id == incident_id
        ]
        return executions[offset : offset + limit], len(executions)


class FakeIncidentRepository:
    def __init__(self, incidents=None) -> None:
        self.incidents = incidents or {}

    async def get_by_id_or_raise(self, incident_id: UUID, organization_id: UUID | None = None):
        incident = self.incidents.get(incident_id)
        if incident is None or (organization_id is not None and incident.organization_id != organization_id):
            raise ResourceNotFoundError("ReliabilityIncident", str(incident_id))
        return incident


class FakeAIConfigRepository:
    def __init__(self, configs=None) -> None:
        self.configs = configs or []
        self.updates = []

    async def get_by_organization(self, organization_id: UUID, limit: int = 100, offset: int = 0):
        configs = [config for config in self.configs if config.organization_id == organization_id]
        return configs[offset : offset + limit], len(configs)

    async def update(self, config, **kwargs):
        self.updates.append((config, kwargs))
        for key, value in kwargs.items():
            setattr(config, key, value)
        return config


class FakeAuditService:
    def __init__(self) -> None:
        self.logs = []

    async def log_action(self, **kwargs):
        log = SimpleNamespace(id=uuid4(), **kwargs)
        self.logs.append(log)
        return log


def build_service(*, incidents=None, configs=None):
    service = ReliabilitySelfHealingService(FakeSession())  # type: ignore[arg-type]
    execution_repo = FakeExecutionRepository()
    ai_config_repo = FakeAIConfigRepository(configs)
    service._execution_repo = execution_repo  # noqa: SLF001
    service._incident_repo = FakeIncidentRepository(incidents)  # noqa: SLF001
    service._ai_config_repo = ai_config_repo  # noqa: SLF001
    service._audit_service = FakeAuditService()  # noqa: SLF001
    return service, execution_repo, ai_config_repo


def make_config(organization_id, provider, *, api_key="secret", is_active=True):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        provider=provider,
        api_key=api_key,
        is_active=is_active,
    )


def test_lists_only_registered_runbooks_with_schemas() -> None:
    service, _, _ = build_service()

    runbooks = service.list_runbooks()
    runbook_ids = {item["id"] for item in runbooks}

    assert runbook_ids == {"cache.invalidate_tenant_prefix", "ai.provider.failover"}
    for runbook in runbooks:
        assert runbook["risk"] == ReliabilityRunbookRisk.LOW
        assert runbook["permission"] == "reliability.runbook.execute"
        assert runbook["argument_schema"]["type"] == "object"
        assert runbook["preconditions"]
        assert runbook["postconditions"]


@pytest.mark.asyncio
async def test_cache_runbook_dry_run_is_tenant_scoped_and_audited(monkeypatch) -> None:
    organization_id = uuid4()
    service, _, _ = build_service()
    calls = []

    async def fake_delete_pattern(pattern: str) -> int:
        calls.append(pattern)
        return 7

    monkeypatch.setattr(
        "app.modules.reliability.self_healing.cache_backend.cache_delete_pattern",
        fake_delete_pattern,
    )

    execution = await service.execute_runbook(
        organization_id=organization_id,
        runbook_id="cache.invalidate_tenant_prefix",
        arguments={"prefix": "ai", "scope": "conversation"},
        actor_id=uuid4(),
        dry_run=True,
    )

    assert execution.status == ReliabilityRunbookExecutionStatus.SUCCEEDED
    assert execution.result["pattern"] == f"ai:{organization_id}:conversation:*"
    assert execution.result["deleted_count"] == 0
    assert execution.metadata_["autonomous_production_modification"] is False
    assert execution.audit_log_id is not None
    assert calls == []


@pytest.mark.asyncio
async def test_cache_runbook_rejects_arbitrary_patterns() -> None:
    service, _, _ = build_service()

    with pytest.raises(ValidationError):
        await service.execute_runbook(
            organization_id=uuid4(),
            runbook_id="cache.invalidate_tenant_prefix",
            arguments={"prefix": "payments:*", "scope": "*"},
            actor_id=uuid4(),
            dry_run=False,
        )


@pytest.mark.asyncio
async def test_ai_provider_failover_blocks_when_target_is_not_configured() -> None:
    organization_id = uuid4()
    service, _, ai_config_repo = build_service(
        configs=[make_config(organization_id, AIProvider.GEMINI, is_active=True)],
    )

    execution = await service.execute_runbook(
        organization_id=organization_id,
        runbook_id="ai.provider.failover",
        arguments={
            "from_provider": "gemini",
            "to_provider": "openai",
            "reason": "Gemini provider health check is failing",
        },
        actor_id=uuid4(),
        dry_run=False,
    )

    assert execution.status == ReliabilityRunbookExecutionStatus.BLOCKED
    assert "target provider 'openai' is configured" in execution.error
    assert ai_config_repo.updates == []
    assert execution.audit_log_id is not None


@pytest.mark.asyncio
async def test_ai_provider_failover_switches_between_configured_providers() -> None:
    organization_id = uuid4()
    source = make_config(organization_id, AIProvider.GEMINI, is_active=True)
    target = make_config(organization_id, AIProvider.OPENAI, is_active=False)
    service, _, _ = build_service(configs=[source, target])

    execution = await service.execute_runbook(
        organization_id=organization_id,
        runbook_id="ai.provider.failover",
        arguments={
            "from_provider": "gemini",
            "to_provider": "openai",
            "reason": "Shift traffic during provider incident",
        },
        actor_id=uuid4(),
        dry_run=False,
    )

    assert execution.status == ReliabilityRunbookExecutionStatus.SUCCEEDED
    assert source.is_active is False
    assert target.is_active is True
    assert execution.result["from_provider"] == "gemini"
    assert execution.result["to_provider"] == "openai"


@pytest.mark.asyncio
async def test_unknown_runbook_does_not_create_execution() -> None:
    service, execution_repo, _ = build_service()

    with pytest.raises(ResourceNotFoundError):
        await service.execute_runbook(
            organization_id=uuid4(),
            runbook_id="shell.execute_anything",
            arguments={"command": "restart all"},
            actor_id=uuid4(),
            dry_run=False,
        )

    assert execution_repo.executions == []
