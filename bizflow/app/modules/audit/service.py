"""Audit module business logic layer.

Implements audit logging and retrieval mechanics.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.models import AuditChange, AuditLog
from app.modules.audit.repository import AuditLogRepository

logger = get_logger(__name__)

MIN_RETENTION_DAYS = 90
MAX_AUDIT_QUERY_LIMIT = 1000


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
        extra_metadata: Optional[dict[str, Any]] = None,
    ) -> AuditLog:
        """Log an audit action."""
        if entity_id is None and entity_type not in {
            AuditEntityType.SYSTEM,
            AuditEntityType.SECURITY_EVENT,
            AuditEntityType.AUDIT_LOG,
            AuditEntityType.OTHER,
        }:
            raise ValidationError("entity_id is required for business entity audit logs")

        clean_changes = self._normalize_changes(changes)
        log = await self._repo.create(
            user_id=actor_id,
            action=action,
            entity_type=entity_type,
            organization_id=organization_id,
            entity_id=entity_id,
            changes=clean_changes,
            ip_address=self._clean_optional_text(ip_address, max_length=45),
            user_agent=self._clean_optional_text(user_agent, max_length=1000),
            extra_metadata=extra_metadata if extra_metadata is not None else metadata,
        )

        if clean_changes:
            for change in clean_changes:
                change_record = AuditChange.create(
                    audit_log_id=log.id,
                    field_name=change["field"],
                    old_value=self._stringify_value(change.get("old_value")),
                    new_value=self._stringify_value(change.get("new_value")),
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

    @staticmethod
    def _clean_optional_text(value: Optional[str], max_length: int) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value[:max_length]

    @staticmethod
    def _stringify_value(value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value)

    @staticmethod
    def _normalize_changes(changes: Optional[list[dict[str, Any]]]) -> Optional[list[dict[str, Any]]]:
        if not changes:
            return None
        normalized: list[dict[str, Any]] = []
        for change in changes:
            field_name = str(change.get("field") or change.get("field_name") or "").strip()
            if not field_name:
                raise ValidationError("Audit change field cannot be blank")
            normalized.append(
                {
                    "field": field_name,
                    "old_value": change.get("old_value"),
                    "new_value": change.get("new_value"),
                }
            )
        return normalized

    @staticmethod
    def _validate_date_range(start_date: Any = None, end_date: Any = None) -> None:
        if start_date and end_date and end_date <= start_date:
            raise ValidationError("end_date must be after start_date")

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        return max(1, min(limit, MAX_AUDIT_QUERY_LIMIT))

    async def get_log(
        self,
        log_id: UUID,
        organization_id: UUID,
    ) -> AuditLog:
        """Get a single audit log within the current organization."""
        return await self._repo.get_by_id_or_raise(log_id, organization_id)

    async def get_logs(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for an organization with filters."""
        if "target_user_id" in filters and "user_id" not in filters:
            filters["user_id"] = filters.pop("target_user_id")
        self._validate_date_range(filters.get("start_date"), filters.get("end_date"))
        return await self._repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=offset,
            **filters,
        )

    async def get_audit_logs(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> list[AuditLog]:
        """Compatibility helper for internal tools that expect a list of logs."""
        logs, _ = await self.get_logs(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )
        return logs

    async def get_entity_logs(
        self,
        organization_id: UUID,
        entity_type: AuditEntityType,
        entity_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific entity."""
        return await self._repo.get_by_entity(
            organization_id=organization_id,
            entity_type=entity_type,
            entity_id=entity_id,
            limit=self._clamp_limit(limit),
            offset=offset,
        )

    async def get_user_logs(
        self,
        organization_id: UUID,
        target_user_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AuditLog], int]:
        """Get audit logs for a specific user/actor."""
        return await self._repo.get_by_user(
            organization_id=organization_id,
            user_id=target_user_id,
            limit=self._clamp_limit(limit),
            offset=offset,
        )

    async def cleanup_old_logs(
        self,
        days: int = 365,
        organization_id: Optional[UUID] = None,
    ) -> int:
        """Clean up old audit logs."""
        if days < MIN_RETENTION_DAYS:
            raise ValidationError(f"Audit retention must be at least {MIN_RETENTION_DAYS} days")
        logger.info(
            "audit_cleanup_started",
            days=days,
            organization_id=str(organization_id) if organization_id else None,
            requested_at=utc_now().isoformat(),
        )
        return await self._repo.cleanup_old_logs(days, organization_id=organization_id)
