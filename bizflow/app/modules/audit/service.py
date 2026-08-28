"""Audit module business logic layer.

Implements audit logging and retrieval mechanics.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.models import AuditChange, AuditLog
from app.modules.audit.repository import AuditLogRepository

logger = get_logger(__name__)


class AuditService:
    """Audit service for logging and retrieving audit trails."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize audit service."""
        self._session = session
        self._repo = AuditLogRepository(session)

    async def log_action(
        self,
        actor_id: Optional[UUID],
        action: AuditAction,
        entity_type: AuditEntityType,
        organization_id: Optional[UUID] = None,
        entity_id: Optional[UUID] = None,
        changes: Optional[list[dict[str, Any]]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuditLog:
        """Log an audit action."""
        log = await self._repo.create(
            user_id=actor_id,
            action=action,
            entity_type=entity_type,
            organization_id=organization_id,
            entity_id=entity_id,
            changes=changes,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata,
        )

        if changes:
            for change in changes:
                change_record = AuditChange.create(
                    audit_log_id=log.id,
                    field_name=change.get("field", ""),
                    old_value=str(change.get("old_value")) if change.get("old_value") is not None else None,
                    new_value=str(change.get("new_value")) if change.get("new_value") is not None else None,
                )
                self._session.add(change_record)

            await self._session.flush()

        logger.info(
            "audit_log_created",
            log_id=str(log.id),
            actor_id=str(actor_id) if actor_id else None,
            action=action,
            entity=entity_type,
        )

        return log

    async def get_logs(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for an organization with filters."""
        return await self._repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def get_entity_logs(
        self,
        entity_type: AuditEntityType,
        entity_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific entity."""
        return await self._repo.get_by_entity(
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
            offset=offset,
        )

    async def get_user_logs(
        self,
        target_user_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific user/actor."""
        return await self._repo.get_by_user(
            user_id=target_user_id,
            limit=limit,
            offset=offset,
        )

    async def cleanup_old_logs(self, days: int = 365) -> int:
        """Clean up old audit logs."""
        return await self._repo.cleanup_old_logs(days)