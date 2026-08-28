"""BizFlow Access domain models.

The Access module owns authorization primitives:
- permissions
- roles
- role-permission assignments
- user role assignments (with scope)

Organization membership remains owned by the Organization module.
Access NEVER trusts organization_id from the caller — every assignment
is validated against a resolved membership + role tenant match in both
the database schema and the service layer.

Canonical Authorization Invariants Enforced:
1. Composite FK: RoleAssignment(role_id, organization_id) -> Role(id, organization_id)
2. Unique System Roles: Partial unique index on roles.code WHERE organization_id IS NULL
3. Role Governance: role_type dictates ownership (SYSTEM vs ORGANIZATION),
   is_managed dictates immutability (system-seeded managed vs user custom).
4. Lifecycle Querying: Hybrid property `is_effective` checks active, un-revoked, and non-expired status.
5. Bootstrapping Integrity: System-created initial owner assignments set `is_system_bootstrap=True`
   while maintaining full DB constraints and auditability.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    and_,
    func,
    or_,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.utils import utc_now
from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.identity.models import User
    from app.modules.organization.models import Organization


class RoleType(str, Enum):
    SYSTEM = "system"
    ORGANIZATION = "organization"


class ScopeType(str, Enum):
    ORGANIZATION = "organization"
    BRANCH = "branch"
    WAREHOUSE = "warehouse"
    TEAM = "team"
    RESOURCE = "resource"


# Sentinel used to make "no specific scope target" comparable in a unique
# index — Postgres treats NULL as distinct-from-NULL, so two active
# organization-scope assignments (scope_id IS NULL) would otherwise both
# be allowed to exist.
NULL_SCOPE_SENTINEL = "00000000-0000-0000-0000-000000000000"


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(
        String(150), nullable=False, unique=True, index=True,
        doc="Canonical permission key, e.g. 'sales.order.create'. Referenced by business modules."
    )
    module: Mapped[str] = mapped_column(String(50), nullable=False, index=True, doc="Owning business module")
    resource: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_managed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true",
        doc="True if platform-managed permission definition. Prevents accidental deletion."
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    role_permissions: Mapped[list[RolePermission]] = relationship(
        back_populates="permission", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("code ~ '^[a-z0-9_]+(\\.[a-z0-9_]+){1,3}$'", name="ck_permissions_code_format"),
    )


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True, index=True,
        doc="NULL for system-wide roles. Required for organization roles."
    )
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    role_type: Mapped[RoleType] = mapped_column(
        SQLEnum(RoleType, native_enum=False, length=30, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        doc="Dictates ownership: 'system' (global) vs 'organization' (tenant-owned)."
    )
    is_managed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
        doc="Dictates mutability: True for system/seeded default roles that users cannot edit or delete."
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    role_permissions: Mapped[list[RolePermission]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )
    assignments: Mapped[list[RoleAssignment]] = relationship(
        back_populates="role", cascade="all, delete-orphan",
        foreign_keys="[RoleAssignment.role_id]"
    )

    __table_args__ = (
        # Composite unique constraint for Organization roles
        UniqueConstraint("organization_id", "code", name="uq_roles_organization_code"),
        # Enforce unique system role codes where organization_id IS NULL
        Index(
            "uix_roles_system_code_unique",
            "code",
            unique=True,
            postgresql_where=text("organization_id IS NULL AND LOWER(role_type::text) = 'system'"),
        ),
        # Target constraint for RoleAssignment's tenant-matching composite foreign key
        UniqueConstraint("id", "organization_id", name="uq_roles_id_organization_id"),
        Index("ix_roles_org_active", "organization_id", "is_active"),
        CheckConstraint(
            "(LOWER(role_type::text) = 'system' AND organization_id IS NULL) "
            "OR (LOWER(role_type::text) = 'organization' AND organization_id IS NOT NULL)",
            name="ck_roles_type_org_consistency",
        ),
    )


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )
    permission_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    role: Mapped[Role] = relationship(back_populates="role_permissions")
    permission: Mapped[Permission] = relationship(back_populates="role_permissions")


class RoleAssignment(Base):
    __tablename__ = "role_assignments"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scope_type: Mapped[ScopeType] = mapped_column(
        SQLEnum(ScopeType, native_enum=False, length=30, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ScopeType.ORGANIZATION,
    )
    scope_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        index=True,
        doc="Branch/Warehouse/Team/Resource UUID. Polymorphic identifier validated at service layer.",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    is_system_bootstrap: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
        doc="True if created by platform initialization (e.g. bootstrap organization owner)."
    )
    granted_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="Audit: Grantor"
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="Audit: Revoker"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    role: Mapped[Role] = relationship(back_populates="assignments", foreign_keys=[role_id])

    @hybrid_property
    def is_effective(self) -> bool:
        """Evaluates canonical active state including lifecycle boundaries."""
        now = utc_now()
        if not self.is_active or self.revoked_at is not None:
            return False
        if self.expires_at is not None and self.expires_at <= now:
            return False
        return True

    @is_effective.expression
    def is_effective(cls):
        """Generates raw SQL evaluation for active, non-revoked, non-expired assignments."""
        now = func.now()
        return and_(
            cls.is_active == True,  # noqa: E712
            cls.revoked_at.is_(None),
            or_(cls.expires_at.is_(None), cls.expires_at > now),
        )

    __table_args__ = (
        # Tenant Integrity Composite Foreign Key:
        # Guarantees role belongs to the organization_id declared in this assignment.
        ForeignKeyConstraint(
            ["role_id", "organization_id"],
            ["roles.id", "roles.organization_id"],
            ondelete="CASCADE",
            name="fk_role_assignments_role_tenant_match",
        ),
        Index("ix_role_assignments_user_org", "user_id", "organization_id"),
        Index("ix_role_assignments_user_org_active", "user_id", "organization_id", "is_active"),
        Index(
            "ix_role_assignments_user_org_effective",
            "user_id",
            "organization_id",
            "is_active",
            "revoked_at",
            "expires_at",
        ),
        Index("ix_role_assignments_scope", "organization_id", "scope_type", "scope_id"),
        # Unique active assignment per user, role, org, scope combination
        Index(
            "uix_role_assignments_active_unique",
            "user_id",
            "role_id",
            "organization_id",
            "scope_type",
            func.coalesce(text("scope_id"), text(f"'{NULL_SCOPE_SENTINEL}'::uuid")),
            unique=True,
            postgresql_where=text("is_active = TRUE AND revoked_at IS NULL"),
        ),
        CheckConstraint(
            "(LOWER(scope_type::text) = 'organization' AND scope_id IS NULL) OR (LOWER(scope_type::text) != 'organization')",
            name="ck_role_assignments_org_scope_no_id",
        ),
        CheckConstraint(
            "(revoked_at IS NULL) OR (revoked_at IS NOT NULL AND is_active = FALSE)",
            name="ck_role_assignments_revoked_inactive_sync",
        ),
    )