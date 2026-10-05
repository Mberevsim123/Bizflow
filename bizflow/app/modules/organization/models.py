"""Organization module SQLAlchemy models.

Tenants, branches, warehouses, and organization membership with bulletproof
multi-tenant isolation, composite FK bounds, and JSON mutability.
"""
from datetime import datetime
import re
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
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import OrganizationStatus
from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.identity.models import User


SLUG_REGEX = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
CODE_REGEX = r"^[A-Z0-9_\-]{2,20}$"


def normalize_slug(slug: str) -> str:
    """Normalize and validate organization slug.

    Converts spaces to hyphens and lowercases input. Rejects malformed strings.
    """
    if not slug or not isinstance(slug, str):
        raise ValueError("Organization slug must be a non-empty string")

    processed = slug.strip().lower().replace(" ", "-")
    processed = re.sub(r"-+", "-", processed)

    if not re.match(SLUG_REGEX, processed):
        raise ValueError("Organization slug must contain only lowercase alphanumeric characters and hyphens")

    return processed


def normalize_code(code: str) -> str:
    """Normalize and validate branch/warehouse code.

    Uppercases input and validates format. Rejects malformed strings.
    """
    if not code or not isinstance(code, str):
        raise ValueError("Code must be a non-empty string")

    processed = code.strip().upper()

    if not re.match(CODE_REGEX, processed):
        raise ValueError("Code must be 2 to 20 characters long containing uppercase alphanumeric characters, underscores, or hyphens")

    return processed


class Organization(Base):
    """Organization/tenant model representing a business entity in multi-tenant architecture."""

    __tablename__ = "organizations"

    # Field declarations
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique organization identifier")
    name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Organization name")
    slug: Mapped[str] = mapped_column(String(100), nullable=False, doc="URL-friendly unique identifier")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, doc="Organization description")
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True, doc="Organization logo URL")
    status: Mapped[OrganizationStatus] = mapped_column(
        SQLEnum(
            OrganizationStatus,
            native_enum=False,
            length=50,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=OrganizationStatus.ACTIVE,
        nullable=False,
        doc="Organization status",
    )
    settings: Mapped[dict | None] = mapped_column(
        MutableDict.as_mutable(JSONB),
        nullable=True,
        doc="Organization-specific settings with auto-mutation tracking",
    )
    
    subscription_plan: Mapped[str | None] = mapped_column(String(50), nullable=True, doc="Current subscription plan")
    subscription_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Subscription expiration date",
    )
    business_scope_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        index=True,
        doc="Ownership/workspace boundary for authorized cross-organization switching.",
    )
    created_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="ID of the user who created this organization",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Soft delete timestamp",
    )

    # Relationships
    memberships: Mapped[list["OrganizationMembership"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    branches: Mapped[list["Branch"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    warehouses: Mapped[list["Warehouse"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        overlaps="organization",
    )
    created_by_user: Mapped["User | None"] = relationship(foreign_keys=[created_by], lazy="selectin")

    __table_args__ = (
        Index("uix_organizations_slug_active", func.lower(slug), unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index("ix_organizations_business_scope_status", business_scope_id, status),
        Index("ix_organizations_status", status),
        Index("ix_organizations_created_by", created_by),
        CheckConstraint("(deleted_at IS NULL) OR (status = 'cancelled')", name="ck_organizations_deleted_status_sync"),
        CheckConstraint("slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'", name="ck_organizations_slug_format"),
    )

    @classmethod
    def create(
        cls,
        name: str,
        slug: str,
        description: str | None = None,
        created_by: UUID | None = None,
        business_scope_id: UUID | None = None,
        settings: dict | None = None,
    ) -> "Organization":
        if not name or not name.strip():
            raise ValueError("Organization name cannot be empty")

        return cls(
            name=name.strip(),
            slug=normalize_slug(slug),
            description=description.strip() if description else None,
            business_scope_id=business_scope_id or uuid4(),
            created_by=created_by,
            settings=settings or {},
            status=OrganizationStatus.ACTIVE,
        )

    def is_active(self) -> bool:
        return self.status == OrganizationStatus.ACTIVE and self.deleted_at is None

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Soft delete organization and transition status to CANCELLED."""
        self.deleted_at = utc_now()
        self.status = OrganizationStatus.CANCELLED

    def restore(self) -> None:
        """Restore soft-deleted organization to ACTIVE status."""
        if not self.is_deleted():
            raise ValueError("Cannot restore an organization that is not soft-deleted")
        self.deleted_at = None
        self.status = OrganizationStatus.ACTIVE

    def has_active_subscription(self) -> bool:
        if self.subscription_expires_at is None:
            return True
        return utc_now() < self.subscription_expires_at

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name}, slug={self.slug})>"


class Branch(Base):
    """Organization branch/office model representing physical tenant locations."""

    __tablename__ = "branches"

    # Field declarations
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique branch identifier")
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Branch name")
    code: Mapped[str] = mapped_column(String(20), nullable=False, doc="Branch code")
    address_line1: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Street address line 1")
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Street address line 2")
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, doc="City")
    state: Mapped[str | None] = mapped_column(String(100), nullable=True, doc="State or province")
    country: Mapped[str | None] = mapped_column(String(2), nullable=True, doc="Country code (ISO 3166-1 alpha-2)")
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True, doc="Postal or ZIP code")
    phone_number: Mapped[str | None] = mapped_column(String(20), nullable=True, doc="Branch phone number")
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Branch email address")
    is_headquarters: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether this is headquarters")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether branch is active")
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        MutableDict.as_mutable(JSON),
        nullable=True,
        doc="Additional metadata with auto-mutation tracking",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="branches")
    warehouses: Mapped[list["Warehouse"]] = relationship(
        back_populates="branch",
        primaryjoin="and_(Branch.id == Warehouse.branch_id, Branch.organization_id == Warehouse.organization_id)",
        passive_deletes=True,
        lazy="selectin",
        overlaps="warehouses,organization",
    )

    __table_args__ = (
        Index("ix_branches_organization_id", organization_id),
        Index("ix_branches_is_active", is_active),
        Index("uix_branches_organization_code", organization_id, func.upper(code), unique=True),
        Index("uix_branches_one_hq_per_org", organization_id, unique=True, postgresql_where=text("is_headquarters = TRUE AND is_active = TRUE")),
        UniqueConstraint("organization_id", "id", name="uq_branches_organization_id_id"),
        CheckConstraint("code ~ '^[A-Z0-9_\\-]{2,20}$'", name="ck_branches_code_format"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        code: str,
        is_headquarters: bool = False,
        **kwargs,
    ) -> "Branch":
        if not name or not name.strip():
            raise ValueError("Branch name cannot be empty")

        return cls(
            organization_id=organization_id,
            name=name.strip(),
            code=normalize_code(code),
            is_headquarters=is_headquarters,
            **kwargs,
        )

    def set_headquarters(self, value: bool = True) -> None:
        """Mark or unmark branch as headquarters.

        Note: Promoting a branch to HQ requires clearing existing HQ flags in the service layer.
        """
        self.is_headquarters = value

    def __repr__(self) -> str:
        return f"<Branch(id={self.id}, org_id={self.organization_id}, code={self.code})>"


class Warehouse(Base):
    """Organization warehouse model representing physical or virtual inventory locations."""

    __tablename__ = "warehouses"

    # Field declarations
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique warehouse identifier")
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    branch_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
        doc="Associated branch ID (must belong to same organization)",
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Warehouse name")
    code: Mapped[str] = mapped_column(String(20), nullable=False, doc="Warehouse code")
    type: Mapped[str] = mapped_column(
        String(50),
        default="physical",
        nullable=False,
        doc="Warehouse type (physical, virtual, drop-ship)",
    )
    address_line1: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Street address line 1")
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True, doc="Street address line 2")
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, doc="City")
    state: Mapped[str | None] = mapped_column(String(100), nullable=True, doc="State or province")
    country: Mapped[str | None] = mapped_column(String(2), nullable=True, doc="Country code (ISO 3166-1 alpha-2)")
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True, doc="Postal or ZIP code")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether warehouse is active")
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether this is the default warehouse")
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        MutableDict.as_mutable(JSON),
        nullable=True,
        doc="Additional metadata with auto-mutation tracking",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        back_populates="warehouses",
        overlaps="branch,warehouses",
    )
    branch: Mapped["Branch | None"] = relationship(
        back_populates="warehouses",
        primaryjoin="and_(Warehouse.branch_id == Branch.id, Warehouse.organization_id == Branch.organization_id)",
        overlaps="organization,warehouses",
    )

    __table_args__ = (
        Index("ix_warehouses_organization_id", organization_id),
        Index("ix_warehouses_branch_id", branch_id),
        Index("ix_warehouses_is_active", is_active),
        Index("uix_warehouses_organization_code", organization_id, func.upper(code), unique=True),
        Index("uix_warehouses_one_default_per_org", organization_id, unique=True, postgresql_where=text("is_default = TRUE AND is_active = TRUE")),
        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            ondelete="SET NULL",
            name="fk_warehouses_branch_organization_composite",
        ),
        CheckConstraint("code ~ '^[A-Z0-9_\\-]{2,20}$'", name="ck_warehouses_code_format"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        code: str,
        branch_id: UUID | None = None,
        is_default: bool = False,
        **kwargs,
    ) -> "Warehouse":
        if not name or not name.strip():
            raise ValueError("Warehouse name cannot be empty")

        return cls(
            organization_id=organization_id,
            name=name.strip(),
            code=normalize_code(code),
            branch_id=branch_id,
            is_default=is_default,
            **kwargs,
        )

    def set_default(self, value: bool = True) -> None:
        """Mark or unmark warehouse as tenant default.

        Note: Promoting a warehouse to default requires clearing existing default flags in the service layer.
        """
        self.is_default = value

    def __repr__(self) -> str:
        return f"<Warehouse(id={self.id}, org_id={self.organization_id}, code={self.code})>"


class OrganizationMembership(Base):
    """User membership in an organization.

    OrganizationMembership establishes tenant membership and controls the
    membership lifecycle only. Authorization, roles, permissions, and
    scope-based access are owned exclusively by the Access module.
    """

    __tablename__ = "organization_memberships"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique membership identifier",
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        doc="User ID",
    )

    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the membership is currently active",
    )

    invited_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="ID of the user who sent the invitation",
    )

    invited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When the invitation was created",
    )

    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When the invitation was accepted",
    )

    joined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="When the user joined the organization",
    )

    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        MutableDict.as_mutable(JSON),
        nullable=True,
        doc="Additional membership metadata with automatic mutation tracking",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Membership creation timestamp",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Membership last-update timestamp",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        back_populates="memberships",
        foreign_keys=[user_id],
        lazy="selectin",
    )

    organization: Mapped["Organization"] = relationship(
        back_populates="memberships",
        lazy="selectin",
    )

    inviter: Mapped["User | None"] = relationship(
        foreign_keys=[invited_by],
        lazy="selectin",
    )

    __table_args__ = (
        Index(
            "ix_memberships_user_id",
            user_id,
        ),
        Index(
            "ix_memberships_organization_id",
            organization_id,
        ),
        Index(
            "uix_memberships_user_organization_active",
            user_id,
            organization_id,
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
        CheckConstraint(
            "(accepted_at IS NULL AND joined_at IS NULL) "
            "OR "
            "(accepted_at IS NOT NULL AND joined_at IS NOT NULL)",
            name="ck_memberships_joined_accepted_sync",
        ),
    )

    @classmethod
    def create(
        cls,
        user_id: UUID,
        organization_id: UUID,
        invited_by: UUID | None = None,
    ) -> "OrganizationMembership":
        """Create a direct membership or an invitation."""
        now = utc_now()
        is_invitation = invited_by is not None

        return cls(
            user_id=user_id,
            organization_id=organization_id,
            invited_by=invited_by,
            invited_at=now if is_invitation else None,
            accepted_at=None if is_invitation else now,
            joined_at=None if is_invitation else now,
            is_active=not is_invitation,
        )

    def accept_invitation(self) -> None:
        """Accept the membership invitation idempotently."""
        if self.is_active and self.accepted_at is not None:
            return

        now = utc_now()

        if self.accepted_at is None:
            self.accepted_at = now

        if self.joined_at is None:
            self.joined_at = now

        self.is_active = True

    def deactivate(self) -> None:
        """Deactivate the membership idempotently."""
        self.is_active = False

    def reactivate(self) -> None:
        """Reactivate a previously accepted membership."""
        if self.accepted_at is None:
            raise ValueError(
                "Cannot reactivate a membership that has never been accepted"
            )

        self.is_active = True

    def has_joined(self) -> bool:
        """Return whether the user has completed organization membership."""
        return (
            self.accepted_at is not None
            and self.joined_at is not None
        )

    def __repr__(self) -> str:
        return (
            f"<OrganizationMembership("
            f"user_id={self.user_id}, "
            f"org_id={self.organization_id}, "
            f"is_active={self.is_active}"
            f")>"
        )
