"""Reliability module repository layer."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ResourceNotFoundError
from app.modules.reliability.enums import (
    IncidentStatus,
    ReliabilitySeverity,
    ReliabilitySignalType,
)
from app.modules.reliability.models import (
    ReliabilityAgentRun,
    ReliabilityIncident,
    ReliabilityPRAutomationRun,
    ReliabilityRunbookExecution,
    ReliabilitySignal,
)


class ReliabilitySignalRepository:
    """Data access for reliability signals."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> ReliabilitySignal:
        signal = ReliabilitySignal(**kwargs)
        self._session.add(signal)
        await self._session.flush()
        return signal

    async def get_by_source_event(
        self,
        *,
        organization_id: UUID,
        signal_type: ReliabilitySignalType,
        source: str,
        source_event_id: str,
    ) -> ReliabilitySignal | None:
        stmt = (
            select(ReliabilitySignal)
            .where(ReliabilitySignal.organization_id == organization_id)
            .where(ReliabilitySignal.signal_type == signal_type)
            .where(ReliabilitySignal.source == source)
            .where(ReliabilitySignal.source_event_id == source_event_id)
            .options(selectinload(ReliabilitySignal.incident))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        *,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        signal_type: ReliabilitySignalType | None = None,
        severity: ReliabilitySeverity | None = None,
        incident_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        search: str | None = None,
    ) -> tuple[list[ReliabilitySignal], int]:
        conditions = [ReliabilitySignal.organization_id == organization_id]
        if signal_type is not None:
            conditions.append(ReliabilitySignal.signal_type == signal_type)
        if severity is not None:
            conditions.append(ReliabilitySignal.severity == severity)
        if incident_id is not None:
            conditions.append(ReliabilitySignal.incident_id == incident_id)
        if start_date is not None:
            conditions.append(ReliabilitySignal.observed_at >= start_date)
        if end_date is not None:
            conditions.append(ReliabilitySignal.observed_at <= end_date)
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(
                    ReliabilitySignal.title.ilike(term),
                    ReliabilitySignal.message.ilike(term),
                    ReliabilitySignal.service_name.ilike(term),
                    ReliabilitySignal.source.ilike(term),
                )
            )

        count_stmt = select(func.count()).select_from(ReliabilitySignal).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(ReliabilitySignal)
            .where(and_(*conditions))
            .options(selectinload(ReliabilitySignal.incident))
            .order_by(ReliabilitySignal.observed_at.desc(), ReliabilitySignal.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total


class ReliabilityIncidentRepository:
    """Data access for reliability incidents."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> ReliabilityIncident:
        incident = ReliabilityIncident(**kwargs)
        self._session.add(incident)
        await self._session.flush()
        return incident

    async def get_by_id(
        self,
        incident_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityIncident | None:
        stmt = (
            select(ReliabilityIncident)
            .where(ReliabilityIncident.id == incident_id)
            .options(selectinload(ReliabilityIncident.signals))
        )
        if organization_id is not None:
            stmt = stmt.where(ReliabilityIncident.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        incident_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityIncident:
        incident = await self.get_by_id(incident_id, organization_id)
        if incident is None:
            raise ResourceNotFoundError("ReliabilityIncident", str(incident_id))
        return incident

    async def find_open_for_signal(
        self,
        *,
        organization_id: UUID,
        fingerprint: str,
        service_name: str | None,
        environment: str | None,
    ) -> ReliabilityIncident | None:
        stmt = (
            select(ReliabilityIncident)
            .where(ReliabilityIncident.organization_id == organization_id)
            .where(ReliabilityIncident.fingerprint == fingerprint)
            .where(ReliabilityIncident.status.in_([IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED]))
            .where(ReliabilityIncident.service_name.is_(None) if service_name is None else ReliabilityIncident.service_name == service_name)
            .where(ReliabilityIncident.environment.is_(None) if environment is None else ReliabilityIncident.environment == environment)
            .order_by(ReliabilityIncident.last_seen_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        *,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: IncidentStatus | None = None,
        severity: ReliabilitySeverity | None = None,
        service_name: str | None = None,
        environment: str | None = None,
        search: str | None = None,
    ) -> tuple[list[ReliabilityIncident], int]:
        conditions = [ReliabilityIncident.organization_id == organization_id]
        if status is not None:
            conditions.append(ReliabilityIncident.status == status)
        if severity is not None:
            conditions.append(ReliabilityIncident.severity == severity)
        if service_name:
            conditions.append(ReliabilityIncident.service_name == service_name)
        if environment:
            conditions.append(ReliabilityIncident.environment == environment)
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(
                    ReliabilityIncident.title.ilike(term),
                    ReliabilityIncident.summary.ilike(term),
                    ReliabilityIncident.service_name.ilike(term),
                )
            )

        count_stmt = select(func.count()).select_from(ReliabilityIncident).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(ReliabilityIncident)
            .where(and_(*conditions))
            .order_by(ReliabilityIncident.last_seen_at.desc(), ReliabilityIncident.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, incident: ReliabilityIncident, **kwargs: Any) -> ReliabilityIncident:
        for key, value in kwargs.items():
            if hasattr(incident, key):
                setattr(incident, key, value)
        await self._session.flush()
        return incident


class ReliabilityAgentRunRepository:
    """Data access for Reliability Agent analysis runs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> ReliabilityAgentRun:
        run = ReliabilityAgentRun(**kwargs)
        self._session.add(run)
        await self._session.flush()
        return run

    async def get_by_id(
        self,
        run_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityAgentRun | None:
        stmt = select(ReliabilityAgentRun).where(ReliabilityAgentRun.id == run_id)
        if organization_id is not None:
            stmt = stmt.where(ReliabilityAgentRun.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        run_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityAgentRun:
        run = await self.get_by_id(run_id, organization_id)
        if run is None:
            raise ResourceNotFoundError("ReliabilityAgentRun", str(run_id))
        return run

    async def get_by_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[ReliabilityAgentRun], int]:
        conditions = [
            ReliabilityAgentRun.organization_id == organization_id,
            ReliabilityAgentRun.incident_id == incident_id,
        ]
        count_stmt = select(func.count()).select_from(ReliabilityAgentRun).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(ReliabilityAgentRun)
            .where(and_(*conditions))
            .order_by(ReliabilityAgentRun.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, run: ReliabilityAgentRun, **kwargs: Any) -> ReliabilityAgentRun:
        for key, value in kwargs.items():
            if hasattr(run, key):
                setattr(run, key, value)
        await self._session.flush()
        return run


class ReliabilityPRAutomationRunRepository:
    """Data access for Reliability Agent PR automation runs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> ReliabilityPRAutomationRun:
        run = ReliabilityPRAutomationRun(**kwargs)
        self._session.add(run)
        await self._session.flush()
        return run

    async def get_by_id(
        self,
        run_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityPRAutomationRun | None:
        stmt = select(ReliabilityPRAutomationRun).where(ReliabilityPRAutomationRun.id == run_id)
        if organization_id is not None:
            stmt = stmt.where(ReliabilityPRAutomationRun.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        run_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityPRAutomationRun:
        run = await self.get_by_id(run_id, organization_id)
        if run is None:
            raise ResourceNotFoundError("ReliabilityPRAutomationRun", str(run_id))
        return run

    async def get_by_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[ReliabilityPRAutomationRun], int]:
        conditions = [
            ReliabilityPRAutomationRun.organization_id == organization_id,
            ReliabilityPRAutomationRun.incident_id == incident_id,
        ]
        count_stmt = select(func.count()).select_from(ReliabilityPRAutomationRun).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(ReliabilityPRAutomationRun)
            .where(and_(*conditions))
            .order_by(ReliabilityPRAutomationRun.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, run: ReliabilityPRAutomationRun, **kwargs: Any) -> ReliabilityPRAutomationRun:
        for key, value in kwargs.items():
            if hasattr(run, key):
                setattr(run, key, value)
        await self._session.flush()
        return run


class ReliabilityRunbookExecutionRepository:
    """Data access for controlled self-healing runbook execution records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, **kwargs: Any) -> ReliabilityRunbookExecution:
        execution = ReliabilityRunbookExecution(**kwargs)
        self._session.add(execution)
        await self._session.flush()
        return execution

    async def get_by_id(
        self,
        execution_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityRunbookExecution | None:
        stmt = select(ReliabilityRunbookExecution).where(ReliabilityRunbookExecution.id == execution_id)
        if organization_id is not None:
            stmt = stmt.where(ReliabilityRunbookExecution.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        execution_id: UUID,
        organization_id: UUID | None = None,
    ) -> ReliabilityRunbookExecution:
        execution = await self.get_by_id(execution_id, organization_id)
        if execution is None:
            raise ResourceNotFoundError("ReliabilityRunbookExecution", str(execution_id))
        return execution

    async def get_by_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[ReliabilityRunbookExecution], int]:
        conditions = [
            ReliabilityRunbookExecution.organization_id == organization_id,
            ReliabilityRunbookExecution.incident_id == incident_id,
        ]
        count_stmt = select(func.count()).select_from(ReliabilityRunbookExecution).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0
        stmt = (
            select(ReliabilityRunbookExecution)
            .where(and_(*conditions))
            .order_by(ReliabilityRunbookExecution.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(
        self,
        execution: ReliabilityRunbookExecution,
        **kwargs: Any,
    ) -> ReliabilityRunbookExecution:
        for key, value in kwargs.items():
            if hasattr(execution, key):
                setattr(execution, key, value)
        await self._session.flush()
        return execution
