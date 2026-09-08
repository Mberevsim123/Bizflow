"""Audit module SQLAlchemy ORM models.

Defines the database schema for immutable audit logging.
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.audit.enums import AuditAction, AuditEntityType

if TYPE_CHECKING:
    from app.modules.identity.models import User
    from app.modules.organization.models import Organization


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique log identifier",
    )
    organization_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        doc="Associated organization ID",
    )
    user_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who performed the action",
    )
    action: Mapped[AuditAction] = mapped_column(
        SQLEnum(AuditAction),
        nullable=False,
        doc="Action performed",
    )
    entity_type: Mapped[AuditEntityType] = mapped_column(
        SQLEnum(AuditEntityType),
        nullable=False,
        doc="Type of entity affected",
    )
    entity_id: Mapped[Optional[UUID]] = mapped_column(
        nullable=True,
        doc="ID of the entity affected",
    )
    changes: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Changes made",
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True,
        doc="Client IP address",
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Client user agent",
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Action timestamp",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    organization: Mapped[Optional["Organization"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    user: Mapped[Optional["User"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    change_records: Mapped[list["AuditChange"]] = relationship(
        back_populates="audit_log",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "timestamp <= created_at",
            name="ck_audit_logs_timestamp_not_far_future",
        ),
        CheckConstraint(
            "entity_id IS NOT NULL OR entity_type IN ('SYSTEM', 'SECURITY_EVENT', 'AUDIT_LOG', 'OTHER')",
            name="ck_audit_logs_entity_id_required_for_business_entities",
        ),
        Index("ix_audit_logs_organization_id", "organization_id"),
        Index("ix_audit_logs_user_id", "user_id"),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_entity_type", "entity_type"),
        Index("ix_audit_logs_entity_id", "entity_id"),
        Index("ix_audit_logs_org_entity", "organization_id", "entity_type", "entity_id"),
        Index("ix_audit_logs_org_user_timestamp", "organization_id", "user_id", "timestamp"),
        Index("ix_audit_logs_org_action_timestamp", "organization_id", "action", "timestamp"),
        Index("ix_audit_logs_timestamp", "timestamp"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        action: AuditAction,
        entity_type: AuditEntityType,
        **kwargs: Any,
    ) -> AuditLog:
        """Create a new audit log instance."""
        return cls(
            action=action,
            entity_type=entity_type,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action}, entity={self.entity_type})>"

    @property
    def user_name(self) -> Optional[str]:
        """Return the actor display name when the user relationship is loaded."""
        if self.user is None:
            return None
        return getattr(self.user, "full_name", None) or getattr(self.user, "name", None)

    @property
    def user_email(self) -> Optional[str]:
        """Return the actor email when the user relationship is loaded."""
        if self.user is None:
            return None
        return getattr(self.user, "email", None)


class AuditChange(Base):
    """Audit change record for tracking field-level changes.

    Attributes:
        id: Unique change identifier.
        audit_log_id: Audit log ID.
        field_name: Name of the field changed.
        old_value: Previous value.
        new_value: New value.
        created_at: Creation timestamp.
    """

    __tablename__ = "audit_changes"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique change identifier",
    )
    audit_log_id: Mapped[UUID] = mapped_column(
        ForeignKey("audit_logs.id", ondelete="CASCADE"),
        nullable=False,
        doc="Audit log ID",
    )
    field_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Name of the field changed",
    )
    old_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Previous value",
    )
    new_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="New value",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    audit_log: Mapped["AuditLog"] = relationship(
        back_populates="change_records",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(field_name)) > 0", name="ck_audit_changes_field_name_not_blank"),
        Index("ix_audit_changes_audit_log_id", "audit_log_id"),
        Index("ix_audit_changes_field_name", "field_name"),
    )

    @classmethod
    def create(
        cls,
        audit_log_id: UUID,
        field_name: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
    ) -> AuditChange:
        """Create a new audit change instance."""
        field_name = field_name.strip()
        if not field_name:
            raise ValueError("Audit change field_name cannot be blank")
        return cls(
            audit_log_id=audit_log_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
        )
