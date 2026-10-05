from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.utils import utc_now
from app.core.exceptions import ValidationError
from app.modules.reliability.enums import (
    HealthEventStatus,
    IncidentStatus,
    ReliabilitySeverity,
    ReliabilitySignalType,
)
from app.modules.reliability.schemas import ReliabilitySignalIngestRequest
from app.modules.reliability.service import ReliabilityService


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeSignalRepository:
    def __init__(self) -> None:
        self.signals: list[SimpleNamespace] = []

    async def create(self, **kwargs):
        signal = SimpleNamespace(id=uuid4(), incident_id=None, incident=None, **kwargs)
        self.signals.append(signal)
        return signal

    async def get_by_source_event(
        self,
        *,
        organization_id: UUID,
        signal_type: ReliabilitySignalType,
        source: str,
        source_event_id: str,
    ):
        for signal in self.signals:
            if (
                signal.organization_id == organization_id
                and signal.signal_type == signal_type
                and signal.source == source
                and signal.source_event_id == source_event_id
            ):
                return signal
        return None


class FakeIncidentRepository:
    def __init__(self) -> None:
        self.incidents: list[SimpleNamespace] = []

    async def create(self, **kwargs):
        incident = SimpleNamespace(id=uuid4(), signals=[], **kwargs)
        self.incidents.append(incident)
        return incident

    async def find_open_for_signal(
        self,
        *,
        organization_id: UUID,
        fingerprint: str,
        service_name: str | None,
        environment: str | None,
    ):
        for incident in self.incidents:
            if (
                incident.organization_id == organization_id
                and incident.fingerprint == fingerprint
                and incident.service_name == service_name
                and incident.environment == environment
                and incident.status in {IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED}
            ):
                return incident
        return None

    async def get_by_id_or_raise(self, incident_id: UUID, organization_id: UUID | None = None):
        for incident in self.incidents:
            if incident.id == incident_id and (
                organization_id is None or incident.organization_id == organization_id
            ):
                return incident
        raise AssertionError("incident not found")

    async def update(self, incident, **kwargs):
        for key, value in kwargs.items():
            setattr(incident, key, value)
        return incident


def build_service() -> tuple[ReliabilityService, FakeSignalRepository, FakeIncidentRepository, FakeSession]:
    session = FakeSession()
    service = ReliabilityService(session)  # type: ignore[arg-type]
    signal_repo = FakeSignalRepository()
    incident_repo = FakeIncidentRepository()
    service._signal_repo = signal_repo
    service._incident_repo = incident_repo
    return service, signal_repo, incident_repo, session


@pytest.mark.asyncio
async def test_exception_ingestion_creates_and_correlates_incident() -> None:
    service, _, incident_repo, session = build_service()
    organization_id = uuid4()
    request = ReliabilitySignalIngestRequest(
        source="sentry",
        service_name="api",
        environment="prod",
        exception_type="RuntimeError",
        message="Payment capture failed for order 123",
    )

    signal, incident, correlated = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=ReliabilitySignalType.EXCEPTION,
        request=request,
        ingested_by_user_id=uuid4(),
    )

    assert correlated is True
    assert incident is not None
    assert signal.incident_id == incident.id
    assert incident.organization_id == organization_id
    assert incident.severity == ReliabilitySeverity.ERROR
    assert incident.signal_count == 1
    assert incident_repo.incidents == [incident]
    assert session.commits == 1


@pytest.mark.asyncio
async def test_matching_signals_increment_existing_open_incident() -> None:
    service, _, _, _ = build_service()
    organization_id = uuid4()
    request = ReliabilitySignalIngestRequest(
        source="worker",
        service_name="jobs",
        environment="prod",
        job_name="sync-inventory",
        message="Timeout after 30 seconds",
    )

    _, first_incident, _ = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=ReliabilitySignalType.FAILED_JOB,
        request=request,
    )
    second_signal, second_incident, _ = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=ReliabilitySignalType.FAILED_JOB,
        request=request,
    )

    assert first_incident is second_incident
    assert second_incident is not None
    assert second_signal.incident_id == second_incident.id
    assert second_incident.signal_count == 2


@pytest.mark.asyncio
async def test_info_log_is_ingested_without_incident() -> None:
    service, _, incident_repo, _ = build_service()

    signal, incident, correlated = await service.ingest_signal(
        organization_id=uuid4(),
        signal_type=ReliabilitySignalType.LOG,
        request=ReliabilitySignalIngestRequest(
            source="app",
            log_level="info",
            message="User opened dashboard",
        ),
    )

    assert signal.severity == ReliabilitySeverity.INFO
    assert incident is None
    assert correlated is False
    assert incident_repo.incidents == []


@pytest.mark.asyncio
async def test_source_event_id_makes_ingestion_idempotent() -> None:
    service, signal_repo, _, session = build_service()
    organization_id = uuid4()
    request = ReliabilitySignalIngestRequest(
        source="health-checker",
        source_event_id="evt-1",
        service_name="api",
        health_status=HealthEventStatus.UNHEALTHY,
    )

    first_signal, first_incident, _ = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=ReliabilitySignalType.HEALTH_EVENT,
        request=request,
    )
    second_signal, second_incident, _ = await service.ingest_signal(
        organization_id=organization_id,
        signal_type=ReliabilitySignalType.HEALTH_EVENT,
        request=request,
    )

    assert first_signal is second_signal
    assert first_incident is second_incident
    assert len(signal_repo.signals) == 1
    assert session.commits == 1


@pytest.mark.asyncio
async def test_metric_ingestion_requires_metric_name() -> None:
    service, _, _, _ = build_service()

    with pytest.raises(ValidationError):
        await service.ingest_signal(
            organization_id=uuid4(),
            signal_type=ReliabilitySignalType.METRIC,
            request=ReliabilitySignalIngestRequest(
                source="prometheus",
            ),
        )


@pytest.mark.asyncio
async def test_update_incident_status_records_actor_and_resolution() -> None:
    service, _, incident_repo, session = build_service()
    organization_id = uuid4()
    actor_id = uuid4()
    incident = await incident_repo.create(
        organization_id=organization_id,
        status=IncidentStatus.OPEN,
        severity=ReliabilitySeverity.ERROR,
        title="API errors",
        summary=None,
        service_name="api",
        environment="prod",
        fingerprint="abc",
        correlation_key="api:prod:abc",
        signal_count=1,
        first_seen_at=utc_now(),
        last_seen_at=utc_now(),
        metadata_=None,
        acknowledged_by_user_id=None,
        acknowledged_at=None,
        resolved_by_user_id=None,
        resolved_at=None,
        resolution_note=None,
    )

    updated = await service.update_incident_status(
        incident_id=incident.id,
        organization_id=organization_id,
        actor_id=actor_id,
        status=IncidentStatus.RESOLVED,
        resolution_note="Deployed fixed worker config",
    )

    assert updated.status == IncidentStatus.RESOLVED
    assert updated.resolved_by_user_id == actor_id
    assert updated.resolved_at is not None
    assert updated.resolution_note == "Deployed fixed worker config"
    assert session.commits == 1
