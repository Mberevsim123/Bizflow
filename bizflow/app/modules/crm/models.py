from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import (
    CustomerStatus,
    LeadStatus,
    LeadSource,
    OpportunityStage,
    CommunicationType,
    CommunicationDirection,
    ActivityType,
    ActivityStatus,
    CustomerType,
    PaymentTerms,
)
from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.organization.models import Organization
    from app.modules.identity.models import User


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique customer identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_type: Mapped[CustomerType] = mapped_column(SQLEnum(CustomerType), default=CustomerType.BUSINESS, nullable=False, doc="Type of customer")
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Company name for business customers")
    display_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Display name for the customer")
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Primary email address")
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Primary phone number")
    tax_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Tax ID or VAT number")
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Website URL")
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Industry sector")
    employee_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, doc="Number of employees")
    annual_revenue: Mapped[Optional[Money]] = mapped_column(Numeric(19, 2), nullable=True, doc="Annual revenue")
    status: Mapped[CustomerStatus] = mapped_column(SQLEnum(CustomerStatus), default=CustomerStatus.ACTIVE, nullable=False, doc="Customer status")
    payment_terms: Mapped[Optional[PaymentTerms]] = mapped_column(SQLEnum(PaymentTerms), nullable=True, doc="Payment terms")
    credit_limit: Mapped[Optional[Money]] = mapped_column(Numeric(19, 2), nullable=True, doc="Credit limit")
    credit_balance: Mapped[Money] = mapped_column(Numeric(19, 2), default=0, nullable=False, doc="Current credit balance")
    address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Street address line 1")
    address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Street address line 2")
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="City")
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="State or province")
    country: Mapped[Optional[str]] = mapped_column(String(2), nullable=True, doc="Country code (ISO 3166-1 alpha-2)")
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, doc="Postal or ZIP code")
    billing_address: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Billing address (if different from primary)")
    shipping_address: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Shipping address (if different from primary)")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Soft delete timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    contacts: Mapped[list["Contact"]] = relationship(back_populates="customer", cascade="all, delete-orphan", lazy="raise")
    communications: Mapped[list["Communication"]] = relationship(back_populates="customer", cascade="all, delete-orphan", lazy="raise")
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="customer", cascade="all, delete-orphan", lazy="raise")
    activities: Mapped[list["Activity"]] = relationship(back_populates="customer", cascade="all, delete-orphan", lazy="raise")
    notes: Mapped[list["Note"]] = relationship(back_populates="customer", cascade="all, delete-orphan", lazy="raise")
    groups: Mapped[list["CustomerGroup"]] = relationship(secondary="customer_group_memberships", back_populates="customers", lazy="raise")

    __table_args__ = (
        Index("ix_customers_organization_id", "organization_id"),
        # Composite indexes matching real query patterns (org-scoped first).
        Index("ix_customers_org_status", "organization_id", "status"),
        Index("ix_customers_org_deleted_at", "organization_id", "deleted_at"),
        Index("ix_customers_email", "email"),
        Index("ix_customers_display_name", "display_name"),
        Index("ix_customers_customer_type", "customer_type"),
        Index("ix_customers_industry", "industry"),
        # Email uniqueness only enforced among non-deleted rows, so a
        # soft-deleted customer's email can be reused within the org.
        Index(
            "uq_customers_org_email_active",
            "organization_id",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL AND email IS NOT NULL"),
        ),
        CheckConstraint("credit_limit IS NULL OR credit_limit >= 0", name="ck_customers_credit_limit_non_negative"),
        CheckConstraint("credit_balance >= 0", name="ck_customers_credit_balance_non_negative"),
        CheckConstraint("annual_revenue IS NULL OR annual_revenue >= 0", name="ck_customers_annual_revenue_non_negative"),
        CheckConstraint("employee_count IS NULL OR employee_count >= 0", name="ck_customers_employee_count_non_negative"),
    )

    @classmethod
    def create(cls, organization_id: UUID, display_name: str, customer_type: CustomerType = CustomerType.BUSINESS, **kwargs: Any) -> Customer:
        """Create a new customer instance."""
        return cls(organization_id=organization_id, display_name=display_name.strip(), customer_type=customer_type, **kwargs)

    def is_active(self) -> bool:
        """Check if the customer is active."""
        return self.status == CustomerStatus.ACTIVE and self.deleted_at is None

    def is_deleted(self) -> bool:
        """Check if the customer is soft-deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Soft delete the customer."""
        self.deleted_at = utc_now()
        self.status = CustomerStatus.INACTIVE

    def get_primary_contact(self) -> Optional[Contact]:
        """Get the primary contact for this customer.

        Requires ``contacts`` to already be eager-loaded on this instance
        (e.g. via ``selectinload(Customer.contacts)``) — accessing it
        otherwise raises, by design (see module docstring).
        """
        return next((c for c in self.contacts if c.is_primary), None)

    def has_credit_available(self, amount: Money) -> bool:
        """Check if the customer has sufficient credit."""
        if self.credit_limit is None:
            return True
        return self.credit_limit - self.credit_balance >= amount

    def __repr__(self) -> str:
        return f"<Customer(id={self.id}, name={self.display_name})>"


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique supplier identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Company name")
    display_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Display name")
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Primary email address")
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Primary phone number")
    tax_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Tax ID or VAT number")
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Website URL")
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Industry sector")
    status: Mapped[CustomerStatus] = mapped_column(SQLEnum(CustomerStatus), default=CustomerStatus.ACTIVE, nullable=False, doc="Supplier status")
    payment_terms: Mapped[Optional[PaymentTerms]] = mapped_column(SQLEnum(PaymentTerms), nullable=True, doc="Payment terms")
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, doc="Typical lead time in days")
    address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Street address line 1")
    address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Street address line 2")
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="City")
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="State or province")
    country: Mapped[Optional[str]] = mapped_column(String(2), nullable=True, doc="Country code (ISO 3166-1 alpha-2)")
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, doc="Postal or ZIP code")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Soft delete timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    contacts: Mapped[list["Contact"]] = relationship(back_populates="supplier", cascade="all, delete-orphan", lazy="raise")
    communications: Mapped[list["Communication"]] = relationship(back_populates="supplier", cascade="all, delete-orphan", lazy="raise")

    __table_args__ = (
        Index("ix_suppliers_organization_id", "organization_id"),
        Index("ix_suppliers_org_status", "organization_id", "status"),
        Index("ix_suppliers_org_deleted_at", "organization_id", "deleted_at"),
        Index("ix_suppliers_email", "email"),
        Index("ix_suppliers_display_name", "display_name"),
        Index("ix_suppliers_industry", "industry"),
        Index(
            "uq_suppliers_org_email_active",
            "organization_id",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL AND email IS NOT NULL"),
        ),
        CheckConstraint("lead_time_days IS NULL OR lead_time_days >= 0", name="ck_suppliers_lead_time_days_non_negative"),
    )

    @classmethod
    def create(cls, organization_id: UUID, company_name: str, display_name: Optional[str] = None, **kwargs: Any) -> Supplier:
        """Create a new supplier instance."""
        return cls(
            organization_id=organization_id,
            company_name=company_name.strip(),
            display_name=display_name.strip() if display_name else company_name.strip(),
            **kwargs,
        )

    def is_active(self) -> bool:
        """Check if the supplier is active."""
        return self.status == CustomerStatus.ACTIVE and self.deleted_at is None

    def is_deleted(self) -> bool:
        """Check if the supplier is soft-deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Soft delete the supplier."""
        self.deleted_at = utc_now()
        self.status = CustomerStatus.INACTIVE

    def __repr__(self) -> str:
        return f"<Supplier(id={self.id}, name={self.company_name})>"


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique contact identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, doc="Associated customer ID")
    supplier_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=True, doc="Associated supplier ID")
    first_name: Mapped[str] = mapped_column(String(100), nullable=False, doc="First name")
    last_name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Last name")
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Email address")
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Phone number")
    mobile: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Mobile phone number")
    job_title: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Job title")
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Department")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether this is the primary contact")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether the contact is active")
    preferred_contact_method: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, doc="Preferred contact method (email, phone, etc.)")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Additional notes")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="contacts", lazy="raise")
    supplier: Mapped[Optional["Supplier"]] = relationship(back_populates="contacts", lazy="raise")

    __table_args__ = (
        Index("ix_contacts_organization_id", "organization_id"),
        Index("ix_contacts_customer_id", "customer_id"),
        Index("ix_contacts_supplier_id", "supplier_id"),
        Index("ix_contacts_email", "email"),
        Index("ix_contacts_is_active", "is_active"),
        Index("ix_contacts_department", "department"),
        UniqueConstraint("organization_id", "customer_id", "email", name="uq_contacts_customer_email"),
        UniqueConstraint("organization_id", "supplier_id", "email", name="uq_contacts_supplier_email"),
        # A contact belongs to exactly one of {customer, supplier}, never both/neither.
        CheckConstraint(
            "num_nonnulls(customer_id, supplier_id) = 1",
            name="ck_contacts_exactly_one_parent",
        ),
        # At most one primary contact per customer / per supplier. Partial
        # unique index — replaces the old plain (non-unique) is_primary index,
        # since a non-enforcing index on that column was giving false confidence.
        Index(
            "uq_contacts_one_primary_per_customer",
            "customer_id",
            unique=True,
            postgresql_where=text("is_primary = true AND customer_id IS NOT NULL"),
        ),
        Index(
            "uq_contacts_one_primary_per_supplier",
            "supplier_id",
            unique=True,
            postgresql_where=text("is_primary = true AND supplier_id IS NOT NULL"),
        ),
    )
    @classmethod
    def create(cls, organization_id: UUID, first_name: str, last_name: str, **kwargs: Any) -> Contact:
        """Create a new contact instance."""
        return cls(organization_id=organization_id, first_name=first_name.strip(), last_name=last_name.strip(), **kwargs)

    def get_full_name(self) -> str:
        """Get the full name of the contact."""
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<Contact(id={self.id}, name={self.get_full_name()})>"

class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique lead identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    assigned_to: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User assigned to this lead")
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Company name")
    contact_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Contact person name")
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Email address")
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Phone number")
    source: Mapped[LeadSource] = mapped_column(SQLEnum(LeadSource), default=LeadSource.OTHER, nullable=False, doc="Lead source")
    status: Mapped[LeadStatus] = mapped_column(SQLEnum(LeadStatus), default=LeadStatus.NEW, nullable=False, doc="Lead status")
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False, doc="Lead score (0-100)")
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Industry sector")
    company_size: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Company size (e.g., 1-10, 11-50, etc.)")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Additional notes")
    converted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Conversion timestamp")
    converted_customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, doc="Customer ID if converted")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    assigned_to_user: Mapped[Optional["User"]] = relationship(foreign_keys=[assigned_to], lazy="raise", viewonly=True)
    converted_customer: Mapped[Optional["Customer"]] = relationship(foreign_keys=[converted_customer_id], lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_leads_organization_id", "organization_id"),
        Index("ix_leads_org_status", "organization_id", "status"),
        Index("ix_leads_assigned_to", "assigned_to"),
        Index("ix_leads_email", "email"),
        Index("ix_leads_source", "source"),
        Index("ix_leads_score", "score"),
        Index("ix_leads_created_at", "created_at"),
        CheckConstraint("score >= 0 AND score <= 100", name="ck_leads_score_range"),
        # Keep status and conversion fields from silently desyncing if a
        # raw UPDATE or migration bypasses Lead.convert().
        CheckConstraint(
            "(status = 'CONVERTED' AND converted_customer_id IS NOT NULL AND converted_at IS NOT NULL) "
            "OR (status != 'CONVERTED' AND converted_customer_id IS NULL AND converted_at IS NULL)",
            name="ck_leads_conversion_consistency",
        ),
    )

    @classmethod
    def create(cls, organization_id: UUID, company_name: str, contact_name: str, **kwargs: Any) -> Lead:
        """Create a new lead instance."""
        return cls(organization_id=organization_id, company_name=company_name.strip(), contact_name=contact_name.strip(), **kwargs)

    def convert(self, customer_id: UUID) -> None:
        """Convert the lead to a customer."""
        self.status = LeadStatus.CONVERTED
        self.converted_at = utc_now()
        self.converted_customer_id = customer_id

    def update_score(self, score: int) -> None:
        """Update the lead score."""
        self.score = max(0, min(100, score))

    def __repr__(self) -> str:
        return f"<Lead(id={self.id}, company={self.company_name}, status={self.status})>"


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique opportunity identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, doc="Associated customer ID")
    assigned_to: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User assigned to this opportunity")
    name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Opportunity name")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Opportunity description")
    stage: Mapped[OpportunityStage] = mapped_column(SQLEnum(OpportunityStage), default=OpportunityStage.PROSPECTING, nullable=False, doc="Pipeline stage")
    value: Mapped[Optional[Money]] = mapped_column(Numeric(19, 2), nullable=True, doc="Opportunity value")
    probability: Mapped[int] = mapped_column(Integer, default=0, nullable=False, doc="Probability of closing (0-100)")
    expected_close_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Expected closing date")
    actual_close_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Actual closing date")
    won_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Win timestamp")
    lost_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Loss timestamp")
    loss_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Reason for loss")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="opportunities", lazy="raise")
    assigned_to_user: Mapped[Optional["User"]] = relationship(foreign_keys=[assigned_to], lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_opportunities_organization_id", "organization_id"),
        # Pipeline-by-stage is the hottest CRM query; serve it with one
        # composite index instead of bitmap-ANDing two single-column ones.
        Index("ix_opportunities_org_stage", "organization_id", "stage"),
        Index("ix_opportunities_customer_id", "customer_id"),
        Index("ix_opportunities_assigned_to", "assigned_to"),
        Index("ix_opportunities_expected_close_date", "expected_close_date"),
        Index("ix_opportunities_created_at", "created_at"),
        CheckConstraint("probability >= 0 AND probability <= 100", name="ck_opportunities_probability_range"),
        CheckConstraint("value IS NULL OR value >= 0", name="ck_opportunities_value_non_negative"),
    )

    @classmethod
    def create(cls, organization_id: UUID, name: str, **kwargs: Any) -> Opportunity:
        """Create a new opportunity instance."""
        return cls(organization_id=organization_id, name=name.strip(), **kwargs)

    def win(self) -> None:
        """Mark the opportunity as won."""
        self.stage = OpportunityStage.CLOSED_WON
        self.won_at = utc_now()
        self.actual_close_date = utc_now()
        self.probability = 100

    def lose(self, reason: str) -> None:
        """Mark the opportunity as lost."""
        self.stage = OpportunityStage.CLOSED_LOST
        self.lost_at = utc_now()
        self.actual_close_date = utc_now()
        self.loss_reason = reason
        self.probability = 0

    def __repr__(self) -> str:
        return f"<Opportunity(id={self.id}, name={self.name}, stage={self.stage})>"


class Communication(Base):
    __tablename__ = "communications"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique communication identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, doc="Associated customer ID")
    supplier_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=True, doc="Associated supplier ID")
    lead_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, doc="Associated lead ID")
    opportunity_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=True, doc="Associated opportunity ID")
    contact_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("contacts.id", ondelete="SET NULL"), nullable=True, doc="Associated contact ID")
    created_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User who created this communication")
    communication_type: Mapped[CommunicationType] = mapped_column(SQLEnum(CommunicationType), nullable=False, doc="Type of communication")
    direction: Mapped[CommunicationDirection] = mapped_column(SQLEnum(CommunicationDirection), default=CommunicationDirection.OUTBOUND, nullable=False, doc="Communication direction")
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Subject line")
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Communication content")
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Scheduled date/time")
    occurred_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Actual occurrence date/time")
    duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, doc="Duration in minutes")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="communications", lazy="raise")
    supplier: Mapped[Optional["Supplier"]] = relationship(back_populates="communications", lazy="raise")
    lead: Mapped[Optional["Lead"]] = relationship(lazy="raise")
    opportunity: Mapped[Optional["Opportunity"]] = relationship(lazy="raise")
    contact: Mapped[Optional["Contact"]] = relationship(lazy="raise")
    created_by_user: Mapped[Optional["User"]] = relationship(foreign_keys=[created_by], lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_communications_organization_id", "organization_id"),
        Index("ix_communications_customer_id", "customer_id"),
        Index("ix_communications_supplier_id", "supplier_id"),
        Index("ix_communications_lead_id", "lead_id"),
        Index("ix_communications_opportunity_id", "opportunity_id"),
        Index("ix_communications_created_by", "created_by"),
        Index("ix_communications_communication_type", "communication_type"),
        Index("ix_communications_direction", "direction"),
        Index("ix_communications_occurred_at", "occurred_at"),
        # A communication is logged against exactly one CRM entity.
        CheckConstraint(
            "num_nonnulls(customer_id, supplier_id, lead_id, opportunity_id) = 1",
            name="ck_communications_exactly_one_parent",
        ),
    )

    @classmethod
    def create(cls, organization_id: UUID, communication_type: CommunicationType, **kwargs: Any) -> Communication:
        """Create a new communication instance."""
        return cls(organization_id=organization_id, communication_type=communication_type, **kwargs)

    def __repr__(self) -> str:
        return f"<Communication(id={self.id}, type={self.communication_type})>"

class CustomerGroup(Base):
    __tablename__ = "customer_groups"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique group identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Group name")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Group description")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether the group is active")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customers: Mapped[list["Customer"]] = relationship(secondary="customer_group_memberships", back_populates="groups", lazy="raise")

    __table_args__ = (
        Index("ix_customer_groups_organization_id", "organization_id"),
        Index("ix_customer_groups_name", "name"),
        Index("ix_customer_groups_is_active", "is_active"),
        UniqueConstraint("organization_id", "name", name="uq_customer_groups_org_name"),
    )

    @classmethod
    def create(cls, organization_id: UUID, name: str, **kwargs: Any) -> CustomerGroup:
        """Create a new customer group instance."""
        return cls(organization_id=organization_id, name=name.strip(), **kwargs)

    def __repr__(self) -> str:
        return f"<CustomerGroup(id={self.id}, name={self.name})>"


class CustomerGroupMembership(Base):
    """Customer group membership association table."""

    __tablename__ = "customer_group_memberships"

    customer_id: Mapped[UUID] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), primary_key=True, doc="Customer ID")
    group_id: Mapped[UUID] = mapped_column(ForeignKey("customer_groups.id", ondelete="CASCADE"), primary_key=True, doc="Group ID")
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="When the customer was added to the group")

    __table_args__ = (
        Index("ix_customer_group_memberships_customer_id", "customer_id"),
        Index("ix_customer_group_memberships_group_id", "group_id"),
    )

class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique activity identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, doc="Associated customer ID")
    lead_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, doc="Associated lead ID")
    opportunity_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=True, doc="Associated opportunity ID")
    assigned_to: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User assigned to this activity")
    created_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User who created this activity")
    activity_type: Mapped[ActivityType] = mapped_column(SQLEnum(ActivityType), nullable=False, doc="Type of activity")
    subject: Mapped[str] = mapped_column(String(255), nullable=False, doc="Activity subject")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Activity description")
    status: Mapped[ActivityStatus] = mapped_column(SQLEnum(ActivityStatus), default=ActivityStatus.PENDING, nullable=False, doc="Activity status")
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False, doc="Priority level (low, medium, high, urgent)")
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Due date")
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Completion timestamp")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="activities", lazy="raise")
    lead: Mapped[Optional["Lead"]] = relationship(lazy="raise")
    opportunity: Mapped[Optional["Opportunity"]] = relationship(lazy="raise")
    assigned_to_user: Mapped[Optional["User"]] = relationship(foreign_keys=[assigned_to], lazy="raise", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(foreign_keys=[created_by], lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_activities_organization_id", "organization_id"),
        # "My open tasks due soon" is the hottest activity query.
        Index("ix_activities_org_status_due_date", "organization_id", "status", "due_date"),
        Index("ix_activities_customer_id", "customer_id"),
        Index("ix_activities_lead_id", "lead_id"),
        Index("ix_activities_opportunity_id", "opportunity_id"),
        Index("ix_activities_assigned_to", "assigned_to"),
        Index("ix_activities_activity_type", "activity_type"),
        Index("ix_activities_priority", "priority"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="ck_activities_priority_valid"),
        # An activity is tied to exactly one of {customer, lead, opportunity}.
        CheckConstraint(
            "num_nonnulls(customer_id, lead_id, opportunity_id) = 1",
            name="ck_activities_exactly_one_parent",
        ),
    )

    @classmethod
    def create(cls, organization_id: UUID, activity_type: ActivityType, subject: str, **kwargs: Any) -> Activity:
        """Create a new activity instance."""
        return cls(organization_id=organization_id, activity_type=activity_type, subject=subject.strip(), **kwargs)

    def complete(self) -> None:
        """Mark the activity as completed."""
        self.status = ActivityStatus.COMPLETED
        self.completed_at = utc_now()

    def __repr__(self) -> str:
        return f"<Activity(id={self.id}, subject={self.subject}, status={self.status})>"

class Note(Base):
    __tablename__ = "notes"
    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique note identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    customer_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, doc="Associated customer ID")
    lead_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, doc="Associated lead ID")
    opportunity_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=True, doc="Associated opportunity ID")
    contact_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("contacts.id", ondelete="CASCADE"), nullable=True, doc="Associated contact ID")
    created_by: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, doc="User who created this note")
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Note title")
    content: Mapped[str] = mapped_column(Text, nullable=False, doc="Note content")
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether the note is private")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, doc="Whether the note is pinned")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)
    customer: Mapped[Optional["Customer"]] = relationship(back_populates="notes", lazy="raise")
    lead: Mapped[Optional["Lead"]] = relationship(lazy="raise")
    opportunity: Mapped[Optional["Opportunity"]] = relationship(lazy="raise")
    contact: Mapped[Optional["Contact"]] = relationship(lazy="raise")
    created_by_user: Mapped[Optional["User"]] = relationship(foreign_keys=[created_by], lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_notes_organization_id", "organization_id"),
        Index("ix_notes_customer_id", "customer_id"),
        Index("ix_notes_lead_id", "lead_id"),
        Index("ix_notes_opportunity_id", "opportunity_id"),
        Index("ix_notes_contact_id", "contact_id"),
        Index("ix_notes_created_by", "created_by"),
        Index("ix_notes_is_private", "is_private"),
        Index("ix_notes_pinned", "pinned"),
        # A note is attached to exactly one of {customer, lead, opportunity, contact}.
        CheckConstraint(
            "num_nonnulls(customer_id, lead_id, opportunity_id, contact_id) = 1",
            name="ck_notes_exactly_one_parent",
        ),
    )

    @classmethod
    def create(cls, organization_id: UUID, content: str, **kwargs: Any) -> Note:
        """Create a new note instance."""
        return cls(organization_id=organization_id, content=content.strip(), **kwargs)

    def __repr__(self) -> str:
        return f"<Note(id={self.id}, title={self.title})>"

class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique segment identifier")
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID")
    name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Segment name")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Segment description")
    criteria: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict, doc="JSON criteria for dynamic segmentation")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, doc="Whether the segment is active")
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, doc="Additional metadata")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, doc="Creation timestamp")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False, doc="Last update timestamp")
    organization: Mapped["Organization"] = relationship(lazy="raise", viewonly=True)

    __table_args__ = (
        Index("ix_customer_segments_organization_id", "organization_id"),
        Index("ix_customer_segments_name", "name"),
        Index("ix_customer_segments_is_active", "is_active"),
        UniqueConstraint("organization_id", "name", name="uq_customer_segments_org_name"),
    )

    @classmethod
    def create(cls, organization_id: UUID, name: str, **kwargs: Any) -> CustomerSegment:
        """Create a new customer segment instance."""
        return cls(organization_id=organization_id, name=name.strip(), **kwargs)

    def __repr__(self) -> str:
        return f"<CustomerSegment(id={self.id}, name={self.name})>"