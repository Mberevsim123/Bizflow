from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.organization import models as organization_models  # noqa: F401
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.service import AuditService


class FakeSession:
    def __init__(self) -> None:
        self.added = []

    def add(self, obj) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class FakeAuditRepository:
    def __init__(self, logs: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.logs = logs or {}
        self.created_kwargs: dict | None = None
        self.organization_id: UUID | None = None
        self.user_id: UUID | None = None
        self.entity_type: AuditEntityType | None = None
        self.entity_id: UUID | None = None
        self.cleaned_days: int | None = None

    async def create(self, **kwargs):
        self.created_kwargs = kwargs
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_id_or_raise(self, log_id: UUID, organization_id: UUID | None = None):
        log = self.logs.get(log_id)
        if log is None or (organization_id is not None and log.organization_id != organization_id):
            raise ResourceNotFoundError("AuditLog", str(log_id))
        return log

    async def get_by_organization(self, organization_id: UUID, limit: int = 100, offset: int = 0, **filters):
        self.organization_id = organization_id
        self.user_id = filters.get("user_id")
        return list(self.logs.values())[:limit], len(self.logs)

    async def get_by_entity(
        self,
        organization_id: UUID,
        entity_type: AuditEntityType,
        entity_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ):
        self.organization_id = organization_id
        self.entity_type = entity_type
        self.entity_id = entity_id
        return [], 0

    async def get_by_user(self, organization_id: UUID, user_id: UUID, limit: int = 100, offset: int = 0):
        self.organization_id = organization_id
        self.user_id = user_id
        return [], 0

    async def cleanup_old_logs(self, days: int = 365, organization_id: UUID | None = None):
        self.cleaned_days = days
        self.organization_id = organization_id
        return 3


def build_service() -> tuple[AuditService, FakeAuditRepository, FakeSession]:
    session = FakeSession()
    service = AuditService(session)  # type: ignore[arg-type]
    repo = FakeAuditRepository()
    service._repo = repo
    return service, repo, session


@pytest.mark.asyncio
async def test_log_action_writes_extra_metadata_and_change_records() -> None:
    service, repo, session = build_service()
    entity_id = uuid4()

    await service.log_action(
        actor_id=uuid4(),
        organization_id=uuid4(),
        action=AuditAction.UPDATE,
        entity_type=AuditEntityType.CUSTOMER,
        entity_id=entity_id,
        changes=[{"field_name": " status ", "old_value": "lead", "new_value": "active"}],
        metadata={"source": "test"},
    )

    assert repo.created_kwargs is not None
    assert repo.created_kwargs["extra_metadata"] == {"source": "test"}
    assert "metadata" not in repo.created_kwargs
    assert repo.created_kwargs["changes"] == [
        {"field": "status", "old_value": "lead", "new_value": "active"}
    ]
    assert len(session.added) == 1


@pytest.mark.asyncio
async def test_log_action_rejects_business_entity_without_entity_id() -> None:
    service, repo, _ = build_service()

    with pytest.raises(ValidationError):
        await service.log_action(
            actor_id=uuid4(),
            organization_id=uuid4(),
            action=AuditAction.UPDATE,
            entity_type=AuditEntityType.CUSTOMER,
        )

    assert repo.created_kwargs is None


@pytest.mark.asyncio
async def test_get_logs_maps_target_user_filter_to_repository_user_id() -> None:
    service, repo, _ = build_service()
    organization_id = uuid4()
    target_user_id = uuid4()

    await service.get_logs(
        organization_id=organization_id,
        target_user_id=target_user_id,
        limit=5000,
    )

    assert repo.organization_id == organization_id
    assert repo.user_id == target_user_id


@pytest.mark.asyncio
async def test_entity_and_user_logs_are_scoped_to_current_organization() -> None:
    service, repo, _ = build_service()
    organization_id = uuid4()
    user_id = uuid4()
    entity_id = uuid4()

    await service.get_entity_logs(
        organization_id=organization_id,
        entity_type=AuditEntityType.INVOICE,
        entity_id=entity_id,
    )
    assert repo.organization_id == organization_id
    assert repo.entity_id == entity_id

    await service.get_user_logs(
        organization_id=organization_id,
        target_user_id=user_id,
    )
    assert repo.organization_id == organization_id
    assert repo.user_id == user_id


@pytest.mark.asyncio
async def test_cleanup_old_logs_enforces_minimum_retention() -> None:
    service, repo, _ = build_service()

    with pytest.raises(ValidationError):
        await service.cleanup_old_logs(days=30)

    assert repo.cleaned_days is None

    assert await service.cleanup_old_logs(days=365, organization_id=uuid4()) == 3
    assert repo.cleaned_days == 365
