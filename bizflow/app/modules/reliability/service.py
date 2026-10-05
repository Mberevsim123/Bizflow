"""Reliability module business logic."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.modules.reliability.enums import (
    HealthEventStatus,
    IncidentStatus,
    ReliabilitySeverity,
    ReliabilitySignalType,
)
from app.modules.reliability.models import ReliabilityIncident, ReliabilitySignal
from app.modules.reliability.repository import (
    ReliabilityIncidentRepository,
    ReliabilitySignalRepository,
)
from app.modules.reliability.schemas import ReliabilitySignalIngestRequest

logger = get_logger(__name__)

SEVERITY_ORDER = {
    ReliabilitySeverity.INFO: 0,
    ReliabilitySeverity.WARNING: 1,
    ReliabilitySeverity.ERROR: 2,
    ReliabilitySeverity.CRITICAL: 3,
}

LOG_LEVEL_SEVERITY = {
    "trace": ReliabilitySeverity.INFO,
    "debug": ReliabilitySeverity.INFO,
    "info": ReliabilitySeverity.INFO,
    "notice": ReliabilitySeverity.INFO,
    "warn": ReliabilitySeverity.WARNING,
    "warning": ReliabilitySeverity.WARNING,
    "error": ReliabilitySeverity.ERROR,
    "err": ReliabilitySeverity.ERROR,
    "fatal": ReliabilitySeverity.CRITICAL,
    "critical": ReliabilitySeverity.CRITICAL,
    "panic": ReliabilitySeverity.CRITICAL,
}


class ReliabilityService:
    """Reliability ingestion and incident correlation service."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._signal_repo = ReliabilitySignalRepository(session)
        self._incident_repo = ReliabilityIncidentRepository(session)

    @staticmethod
    def _normalize_text(value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @staticmethod
    def _normalize_message_for_fingerprint(value: str | None) -> str:
        if not value:
            return ""
        normalized = value.strip().lower()
        normalized = re.sub(r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b", "<uuid>", normalized)
        normalized = re.sub(r"\b\d+\b", "<num>", normalized)
        normalized = re.sub(r"\s+", " ", normalized)
        return normalized[:500]

    @staticmethod
    def _hash(parts: list[str | None]) -> str:
        raw = "|".join(part or "" for part in parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _max_severity(
        current: ReliabilitySeverity,
        candidate: ReliabilitySeverity,
    ) -> ReliabilitySeverity:
        return candidate if SEVERITY_ORDER[candidate] > SEVERITY_ORDER[current] else current

    def _default_severity(
        self,
        signal_type: ReliabilitySignalType,
        request: ReliabilitySignalIngestRequest,
    ) -> ReliabilitySeverity:
        if request.severity is not None:
            return request.severity
        if signal_type == ReliabilitySignalType.EXCEPTION:
            return ReliabilitySeverity.ERROR
        if signal_type == ReliabilitySignalType.FAILED_JOB:
            return ReliabilitySeverity.ERROR
        if signal_type == ReliabilitySignalType.LOG and request.log_level:
            return LOG_LEVEL_SEVERITY.get(request.log_level.lower(), ReliabilitySeverity.INFO)
        if signal_type == ReliabilitySignalType.HEALTH_EVENT:
            if request.health_status == HealthEventStatus.UNHEALTHY:
                return ReliabilitySeverity.CRITICAL
            if request.health_status == HealthEventStatus.DEGRADED:
                return ReliabilitySeverity.WARNING
        return ReliabilitySeverity.INFO

    def _title_for_signal(
        self,
        signal_type: ReliabilitySignalType,
        request: ReliabilitySignalIngestRequest,
    ) -> str:
        if request.title:
            return request.title[:255]
        if signal_type == ReliabilitySignalType.EXCEPTION:
            return (request.exception_type or "Unhandled exception")[:255]
        if signal_type == ReliabilitySignalType.FAILED_JOB:
            return f"Failed job: {request.job_name or request.job_id or 'unknown'}"[:255]
        if signal_type == ReliabilitySignalType.METRIC:
            return f"Metric anomaly: {request.metric_name or 'unknown'}"[:255]
        if signal_type == ReliabilitySignalType.TRACE:
            return f"Trace event: {request.trace_id or 'unknown'}"[:255]
        if signal_type == ReliabilitySignalType.HEALTH_EVENT:
            status = request.health_status.value if request.health_status else "unknown"
            return f"Health event: {status}"[:255]
        return (request.message or "Log event")[:255]

    def _fingerprint_for_signal(
        self,
        signal_type: ReliabilitySignalType,
        request: ReliabilitySignalIngestRequest,
        title: str,
    ) -> str:
        if request.fingerprint:
            return request.fingerprint
        message_key = self._normalize_message_for_fingerprint(request.message)
        if signal_type == ReliabilitySignalType.EXCEPTION:
            parts = [
                signal_type.value,
                request.service_name,
                request.environment,
                request.exception_type,
                message_key,
            ]
        elif signal_type == ReliabilitySignalType.FAILED_JOB:
            parts = [signal_type.value, request.service_name, request.environment, request.job_name, message_key]
        elif signal_type == ReliabilitySignalType.METRIC:
            parts = [signal_type.value, request.service_name, request.environment, request.metric_name]
        elif signal_type == ReliabilitySignalType.HEALTH_EVENT:
            status = request.health_status.value if request.health_status else None
            parts = [signal_type.value, request.service_name, request.environment, status, title]
        elif signal_type == ReliabilitySignalType.TRACE:
            parts = [signal_type.value, request.service_name, request.environment, request.trace_id, title]
        else:
            parts = [signal_type.value, request.service_name, request.environment, request.log_level, message_key]
        return self._hash(parts)

    def _correlation_key_for_signal(
        self,
        request: ReliabilitySignalIngestRequest,
        fingerprint: str,
    ) -> str:
        if request.correlation_key:
            return request.correlation_key
        service = request.service_name or "unknown-service"
        environment = request.environment or "unknown-environment"
        return f"{service}:{environment}:{fingerprint}"

    @staticmethod
    def _should_correlate(signal_type: ReliabilitySignalType, severity: ReliabilitySeverity) -> bool:
        if signal_type in {
            ReliabilitySignalType.EXCEPTION,
            ReliabilitySignalType.FAILED_JOB,
        }:
            return True
        return SEVERITY_ORDER[severity] >= SEVERITY_ORDER[ReliabilitySeverity.WARNING]

    @staticmethod
    def _payload_for_signal(request: ReliabilitySignalIngestRequest) -> dict[str, Any]:
        payload = dict(request.payload)
        if request.stack_trace:
            payload["stack_trace"] = request.stack_trace
        return payload

    async def ingest_signal(
        self,
        *,
        organization_id: UUID,
        signal_type: ReliabilitySignalType,
        request: ReliabilitySignalIngestRequest,
        ingested_by_user_id: UUID | None = None,
    ) -> tuple[ReliabilitySignal, ReliabilityIncident | None, bool]:
        """Ingest one observability signal and correlate it to an incident if applicable."""
        if signal_type == ReliabilitySignalType.METRIC and request.metric_name is None:
            raise ValidationError("metric_name is required for metric ingestion")
        if signal_type == ReliabilitySignalType.FAILED_JOB and not (request.job_name or request.job_id):
            raise ValidationError("job_name or job_id is required for failed job ingestion")
        if signal_type == ReliabilitySignalType.HEALTH_EVENT and request.health_status is None:
            raise ValidationError("health_status is required for health event ingestion")

        if request.source_event_id:
            existing = await self._signal_repo.get_by_source_event(
                organization_id=organization_id,
                signal_type=signal_type,
                source=request.source,
                source_event_id=request.source_event_id,
            )
            if existing is not None:
                return existing, existing.incident, existing.incident_id is not None

        observed_at = request.observed_at or utc_now()
        title = self._title_for_signal(signal_type, request)
        severity = self._default_severity(signal_type, request)
        fingerprint = self._fingerprint_for_signal(signal_type, request, title)
        correlation_key = self._correlation_key_for_signal(request, fingerprint)

        signal = await self._signal_repo.create(
            organization_id=organization_id,
            ingested_by_user_id=ingested_by_user_id,
            signal_type=signal_type,
            severity=severity,
            source=request.source,
            source_event_id=request.source_event_id,
            service_name=request.service_name,
            environment=request.environment,
            title=title,
            message=request.message,
            fingerprint=fingerprint,
            correlation_key=correlation_key,
            trace_id=request.trace_id,
            span_id=request.span_id,
            job_name=request.job_name,
            job_id=request.job_id,
            exception_type=request.exception_type,
            log_level=request.log_level.lower() if request.log_level else None,
            metric_name=request.metric_name,
            metric_value=request.metric_value,
            metric_unit=request.metric_unit,
            health_status=request.health_status,
            observed_at=observed_at,
            payload=self._payload_for_signal(request),
            metadata_=request.metadata_,
        )

        incident: ReliabilityIncident | None = None
        correlated = False
        if self._should_correlate(signal_type, severity):
            incident = await self._incident_repo.find_open_for_signal(
                organization_id=organization_id,
                fingerprint=fingerprint,
                service_name=request.service_name,
                environment=request.environment,
            )
            if incident is None:
                incident = await self._incident_repo.create(
                    organization_id=organization_id,
                    status=IncidentStatus.OPEN,
                    severity=severity,
                    title=title,
                    summary=request.message,
                    service_name=request.service_name,
                    environment=request.environment,
                    fingerprint=fingerprint,
                    correlation_key=correlation_key,
                    signal_count=1,
                    first_seen_at=observed_at,
                    last_seen_at=observed_at,
                    metadata_={
                        "created_from_signal_type": signal_type.value,
                        "source": request.source,
                    },
                )
            else:
                incident.severity = self._max_severity(incident.severity, severity)
                incident.last_seen_at = max(incident.last_seen_at, observed_at)
                incident.signal_count += 1
                if not incident.summary and request.message:
                    incident.summary = request.message
                await self._incident_repo.update(incident)
            signal.incident_id = incident.id
            signal.incident = incident
            correlated = True

        await self._session.commit()
        logger.info(
            "reliability_signal_ingested",
            organization_id=str(organization_id),
            signal_id=str(signal.id),
            signal_type=signal_type.value,
            incident_id=str(incident.id) if incident else None,
        )
        return signal, incident, correlated

    async def get_signals(
        self,
        *,
        organization_id: UUID,
        limit: int,
        offset: int,
        signal_type: ReliabilitySignalType | None = None,
        severity: ReliabilitySeverity | None = None,
        incident_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        search: str | None = None,
    ) -> tuple[list[ReliabilitySignal], int]:
        return await self._signal_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            signal_type=signal_type,
            severity=severity,
            incident_id=incident_id,
            start_date=start_date,
            end_date=end_date,
            search=self._normalize_text(search),
        )

    async def get_incidents(
        self,
        *,
        organization_id: UUID,
        limit: int,
        offset: int,
        status: IncidentStatus | None = None,
        severity: ReliabilitySeverity | None = None,
        service_name: str | None = None,
        environment: str | None = None,
        search: str | None = None,
    ) -> tuple[list[ReliabilityIncident], int]:
        return await self._incident_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            severity=severity,
            service_name=self._normalize_text(service_name),
            environment=self._normalize_text(environment),
            search=self._normalize_text(search),
        )

    async def get_incident(self, incident_id: UUID, organization_id: UUID) -> ReliabilityIncident:
        return await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)

    async def update_incident_status(
        self,
        *,
        incident_id: UUID,
        organization_id: UUID,
        actor_id: UUID,
        status: IncidentStatus,
        resolution_note: str | None = None,
    ) -> ReliabilityIncident:
        incident = await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        now = utc_now()
        updates: dict[str, Any] = {"status": status}
        if status == IncidentStatus.ACKNOWLEDGED:
            updates["acknowledged_by_user_id"] = actor_id
            updates["acknowledged_at"] = now
        elif status == IncidentStatus.RESOLVED:
            updates["resolved_by_user_id"] = actor_id
            updates["resolved_at"] = now
            updates["resolution_note"] = resolution_note
        elif status == IncidentStatus.OPEN:
            updates["resolved_by_user_id"] = None
            updates["resolved_at"] = None
            updates["resolution_note"] = None
        incident = await self._incident_repo.update(incident, **updates)
        await self._session.commit()
        return incident
