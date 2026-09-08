"""Audit module repository layer."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.audit.models import AuditLog
from app.modules.audit.enums import AuditAction, AuditEntityType

logger = get_logger(__name__)


class AuditLogRepository:
    """Repository for AuditLog database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> AuditLog:
        """Create a new audit log entry."""
        log = AuditLog.create(**kwargs)
        self._session.add(log)
        await self._session.flush()
        return log

    async def get_by_id(
        self,
        log_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[AuditLog]:
        """Get an audit log by ID."""
        stmt = select(AuditLog).where(AuditLog.id == log_id)
        if organization_id:
            stmt = stmt.where(AuditLog.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(AuditLog.user),
            selectinload(AuditLog.organization),
            selectinload(AuditLog.change_records),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        log_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> AuditLog:
        """Get an audit log by ID or raise ResourceNotFoundError."""
        log = await self.get_by_id(log_id, organization_id)
        if log is None:
            raise ResourceNotFoundError("AuditLog", str(log_id))
        return log

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        action: Optional[AuditAction] = None,
        entity_type: Optional[AuditEntityType] = None,
        entity_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for an organization with filters."""
        conditions = [AuditLog.organization_id == organization_id]

        if action:
            conditions.append(AuditLog.action == action)
        if entity_type:
            conditions.append(AuditLog.entity_type == entity_type)
        if entity_id:
            conditions.append(AuditLog.entity_id == entity_id)
        if user_id:
            conditions.append(AuditLog.user_id == user_id)
        if start_date:
            conditions.append(AuditLog.timestamp >= start_date)
        if end_date:
            conditions.append(AuditLog.timestamp <= end_date)

        count_stmt = select(func.count()).select_from(AuditLog).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AuditLog)
            .where(and_(*conditions))
            .options(
                selectinload(AuditLog.user),
                selectinload(AuditLog.organization),
            )
            .offset(offset)
            .limit(limit)
            .order_by(AuditLog.timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_entity(
        self,
        organization_id: UUID,
        entity_type: AuditEntityType,
        entity_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific entity."""
        conditions = [
            AuditLog.organization_id == organization_id,
            AuditLog.entity_type == entity_type,
            AuditLog.entity_id == entity_id,
        ]

        count_stmt = select(func.count()).select_from(AuditLog).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AuditLog)
            .where(and_(*conditions))
            .options(
                selectinload(AuditLog.user),
                selectinload(AuditLog.organization),
                selectinload(AuditLog.change_records),
            )
            .offset(offset)
            .limit(limit)
            .order_by(AuditLog.timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_user(
        self,
        organization_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific user."""
        conditions = [
            AuditLog.organization_id == organization_id,
            AuditLog.user_id == user_id,
        ]

        count_stmt = select(func.count()).select_from(AuditLog).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AuditLog)
            .where(and_(*conditions))
            .options(
                selectinload(AuditLog.user),
                selectinload(AuditLog.organization),
                selectinload(AuditLog.change_records),
            )
            .offset(offset)
            .limit(limit)
            .order_by(AuditLog.timestamp.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def cleanup_old_logs(
        self,
        days: int = 365,
        organization_id: Optional[UUID] = None,
    ) -> int:
        """Delete audit logs older than specified days."""
        cutoff = utc_now() - timedelta(days=days)
        conditions = [AuditLog.timestamp < cutoff]
        if organization_id:
            conditions.append(AuditLog.organization_id == organization_id)
        stmt = select(AuditLog).where(and_(*conditions))
        result = await self._session.execute(stmt)
        logs = result.scalars().all()

        for log in logs:
            await self._session.delete(log)

        await self._session.flush()
        return len(logs)
