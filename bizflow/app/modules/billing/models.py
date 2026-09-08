"""Billing module SQLAlchemy ORM models.

Defines the database schema for subscription management and billing.
"""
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
    Enum as SQLEnum,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.billing.enums import (
    SubscriptionStatus,
    BillingPeriod,
    InvoiceStatus,
    PaymentStatus,
    PaymentMethod,
    UsageUnit,
)
if TYPE_CHECKING:
    from app.modules.organization.models import Organization
    from app.modules.crm.models import Customer

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique plan identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Plan name",
    )
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        doc="URL-friendly identifier",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Plan description",
    )
    price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Plan price",
    )
    billing_period: Mapped[BillingPeriod] = mapped_column(
        SQLEnum(BillingPeriod),
        default=BillingPeriod.MONTHLY,
        nullable=False,
        doc="Billing period",
    )
    trial_days: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Trial period in days",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the plan is active",
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is the default plan",
    )
    # NOTE: this is a denormalized JSON snapshot of plan features (legacy /
    # display use), distinct from the normalized `PlanFeature` rows below.
    # Do not rename this column — the relationship to PlanFeature is named
    # `plan_features` (not `features`) specifically to avoid colliding with
    # this attribute. Renaming either one silently breaks the other.
    features: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        doc="Plan features (denormalized JSON snapshot)",
    )
    limits: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        doc="Usage limits",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="plan",
        lazy="selectin",
    )
    # Normalized, queryable plan features (rows in `plan_features` table).
    # Named `plan_features` — not `features` — because `features` above is
    # already a JSON column on this class and SQLAlchemy relationship names
    # cannot shadow existing mapped attributes.
    plan_features: Mapped[list["PlanFeature"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_subscription_plans_price_non_negative"),
        CheckConstraint("trial_days >= 0", name="ck_subscription_plans_trial_days_non_negative"),
        Index("ix_subscription_plans_organization_id", "organization_id"),
        Index("ix_subscription_plans_slug", "slug"),
        Index("ix_subscription_plans_is_active", "is_active"),
        Index("ix_subscription_plans_is_default", "is_default"),
        UniqueConstraint(
            "organization_id",
            "slug",
            name="uq_subscription_plans_org_slug",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        slug: str,
        price: Money = Decimal(0),
        **kwargs: Any,
    ) -> "SubscriptionPlan":
        """Create a new subscription plan instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            slug=slug.strip().lower().replace(" ", "-"),
            price=price,
            **kwargs,
        )

    def get_period_days(self) -> int:
        """Get the number of days in the billing period."""
        period_map = {
            BillingPeriod.MONTHLY: 30,
            BillingPeriod.QUARTERLY: 90,
            BillingPeriod.ANNUAL: 365,
            BillingPeriod.CUSTOM: 30,
        }
        return period_map.get(self.billing_period, 30)

    def __repr__(self) -> str:
        return f"<SubscriptionPlan(id={self.id}, name={self.name}, price={self.price})>"


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique subscription identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("subscription_plans.id", ondelete="CASCADE"),
        nullable=False,
        doc="Plan ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    status: Mapped[SubscriptionStatus] = mapped_column(
        SQLEnum(SubscriptionStatus),
        default=SubscriptionStatus.PENDING,
        nullable=False,
        doc="Subscription status",
    )
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Subscription start date",
    )
    end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Subscription end date",
    )
    trial_end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Trial end date",
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Cancellation timestamp",
    )
    auto_renew: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether to auto-renew",
    )
    billing_day: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
        doc="Day of month for billing",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False,
        doc="Currency code",
    )
    discount: Mapped[float] = mapped_column(
        default=0,
        nullable=False,
        doc="Discount percentage",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    plan: Mapped["SubscriptionPlan"] = relationship(
        back_populates="subscriptions",
        lazy="selectin",
    )
    customer: Mapped["Customer"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    usage: Mapped[list["SubscriptionUsage"]] = relationship(
        back_populates="subscription",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    invoices: Mapped[list["BillingInvoice"]] = relationship(
        back_populates="subscription",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="subscription",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("billing_day >= 1 AND billing_day <= 28", name="ck_subscriptions_billing_day_range"),
        CheckConstraint("discount >= 0 AND discount <= 100", name="ck_subscriptions_discount_range"),
        CheckConstraint("char_length(currency) = 3", name="ck_subscriptions_currency_length"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_subscriptions_end_after_start"),
        CheckConstraint("trial_end_date IS NULL OR trial_end_date >= start_date", name="ck_subscriptions_trial_after_start"),
        CheckConstraint("cancelled_at IS NULL OR status = 'CANCELLED'", name="ck_subscriptions_cancelled_at_status"),
        Index("ix_subscriptions_organization_id", "organization_id"),
        Index("ix_subscriptions_plan_id", "plan_id"),
        Index("ix_subscriptions_customer_id", "customer_id"),
        Index("ix_subscriptions_status", "status"),
        Index("ix_subscriptions_start_date", "start_date"),
        Index("ix_subscriptions_end_date", "end_date"),
        UniqueConstraint(
            "organization_id",
            "customer_id",
            name="uq_subscriptions_org_customer",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        plan_id: UUID,
        customer_id: UUID,
        **kwargs: Any,
    ) -> "Subscription":
        """Create a new subscription instance."""
        return cls(
            organization_id=organization_id,
            plan_id=plan_id,
            customer_id=customer_id,
            **kwargs,
        )

    def activate(self) -> None:
        """Activate the subscription."""
        self.status = SubscriptionStatus.ACTIVE

    def cancel(self) -> None:
        """Cancel the subscription."""
        self.status = SubscriptionStatus.CANCELLED
        self.cancelled_at = utc_now()
        self.auto_renew = False

    def pause(self) -> None:
        """Pause the subscription."""
        self.status = SubscriptionStatus.PAUSED

    def resume(self) -> None:
        """Resume the subscription."""
        self.status = SubscriptionStatus.ACTIVE

    def mark_past_due(self) -> None:
        """Mark the subscription as past due."""
        self.status = SubscriptionStatus.PAST_DUE

    def mark_unpaid(self) -> None:
        """Mark the subscription as unpaid."""
        self.status = SubscriptionStatus.UNPAID

    def is_active(self) -> bool:
        """Check if the subscription is active."""
        return self.status == SubscriptionStatus.ACTIVE

    def is_trialing(self) -> bool:
        """Check if the subscription is in trial."""
        return self.status == SubscriptionStatus.TRIALING

    def is_cancelled(self) -> bool:
        """Check if the subscription is cancelled."""
        return self.status == SubscriptionStatus.CANCELLED

    def is_expired(self) -> bool:
        """Check if the subscription is expired."""
        if self.end_date is None:
            return False
        return utc_now() > self.end_date

    def is_trial_expired(self) -> bool:
        """Check if the trial has expired."""
        if self.trial_end_date is None:
            return False
        return utc_now() > self.trial_end_date

    def days_remaining(self) -> int:
        """Get days remaining in the subscription."""
        if self.end_date is None:
            return 0
        delta = self.end_date - utc_now()
        return max(0, delta.days)

    def days_in_trial(self) -> int:
        """Get days remaining in trial."""
        if self.trial_end_date is None:
            return 0
        delta = self.trial_end_date - utc_now()
        return max(0, delta.days)

    def __repr__(self) -> str:
        return f"<Subscription(id={self.id}, status={self.status}, customer={self.customer_id})>"


class SubscriptionUsage(Base):

    __tablename__ = "subscription_usage"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique usage identifier",
    )
    subscription_id: Mapped[UUID] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"),
        nullable=False,
        doc="Subscription ID",
    )
    metric: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Usage metric name",
    )
    value: Mapped[float] = mapped_column(
        default=0,
        nullable=False,
        doc="Usage value",
    )
    unit: Mapped[UsageUnit] = mapped_column(
        SQLEnum(UsageUnit),
        default=UsageUnit.REQUESTS,
        nullable=False,
        doc="Measurement unit",
    )
    period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="Period start",
    )
    period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="Period end",
    )
    limit: Mapped[Optional[float]] = mapped_column(
        nullable=True,
        doc="Usage limit",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    subscription: Mapped["Subscription"] = relationship(
        back_populates="usage",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("value >= 0", name="ck_subscription_usage_value_non_negative"),
        CheckConstraint("\"limit\" IS NULL OR \"limit\" >= 0", name="ck_subscription_usage_limit_non_negative"),
        CheckConstraint("period_end > period_start", name="ck_subscription_usage_period_valid"),
        CheckConstraint("char_length(metric) > 0", name="ck_subscription_usage_metric_not_blank"),
        Index("ix_subscription_usage_subscription_id", "subscription_id"),
        Index("ix_subscription_usage_metric", "metric"),
        Index("ix_subscription_usage_period_start", "period_start"),
        Index("ix_subscription_usage_period_end", "period_end"),
        UniqueConstraint(
            "subscription_id",
            "metric",
            "period_start",
            name="uq_usage_subscription_metric_period",
        ),
    )

    @classmethod
    def create(
        cls,
        subscription_id: UUID,
        metric: str,
        value: float = 0,
        **kwargs: Any,
    ) -> "SubscriptionUsage":
        """Create a new subscription usage instance."""
        return cls(
            subscription_id=subscription_id,
            metric=metric.strip(),
            value=value,
            **kwargs,
        )

    def add_usage(self, amount: float) -> None:
        """Add usage to the current value."""
        self.value += amount

    def reset(self) -> None:
        """Reset usage to zero."""
        self.value = 0

    def is_exceeded(self) -> bool:
        """Check if usage exceeds the limit."""
        if self.limit is None:
            return False
        return self.value > self.limit

    def percentage_used(self) -> float:
        """Get percentage of limit used."""
        if self.limit is None or self.limit == 0:
            return 0
        return min(100, (self.value / self.limit) * 100)

    def __repr__(self) -> str:
        return f"<SubscriptionUsage(metric={self.metric}, value={self.value})>"


class BillingInvoice(Base):

    __tablename__ = "billing_invoices"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique invoice identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    subscription_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="SET NULL"),
        nullable=True,
        doc="Subscription ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    invoice_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique invoice number",
    )
    status: Mapped[InvoiceStatus] = mapped_column(
        SQLEnum(InvoiceStatus),
        default=InvoiceStatus.DRAFT,
        nullable=False,
        doc="Invoice status",
    )
    invoice_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Invoice date",
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Due date",
    )
    subtotal: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Subtotal before tax",
    )
    tax: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Tax amount",
    )
    discount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Discount amount",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Grand total",
    )
    paid_amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Amount paid",
    )
    balance_due: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Remaining balance",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False,
        doc="Currency code",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    subscription: Mapped[Optional["Subscription"]] = relationship(
        back_populates="invoices",
        lazy="selectin",
    )
    customer: Mapped["Customer"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["BillingInvoiceItem"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "invoice_number", name="uq_billing_invoices_org_number"),
        CheckConstraint("char_length(currency) = 3", name="ck_billing_invoices_currency_length"),
        CheckConstraint("subtotal >= 0", name="ck_billing_invoices_subtotal_non_negative"),
        CheckConstraint("tax >= 0", name="ck_billing_invoices_tax_non_negative"),
        CheckConstraint("discount >= 0", name="ck_billing_invoices_discount_non_negative"),
        CheckConstraint("total >= 0", name="ck_billing_invoices_total_non_negative"),
        CheckConstraint("paid_amount >= 0", name="ck_billing_invoices_paid_amount_non_negative"),
        CheckConstraint("balance_due >= 0", name="ck_billing_invoices_balance_due_non_negative"),
        CheckConstraint("paid_amount <= total", name="ck_billing_invoices_paid_not_above_total"),
        Index("ix_billing_invoices_organization_id", "organization_id"),
        Index("ix_billing_invoices_subscription_id", "subscription_id"),
        Index("ix_billing_invoices_customer_id", "customer_id"),
        Index("ix_billing_invoices_invoice_number", "invoice_number"),
        Index("ix_billing_invoices_status", "status"),
        Index("ix_billing_invoices_invoice_date", "invoice_date"),
        Index("ix_billing_invoices_due_date", "due_date"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        invoice_number: str,
        **kwargs: Any,
    ) -> "BillingInvoice":
        """Create a new invoice instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            invoice_number=invoice_number,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals from items."""
        self.subtotal = sum(item.subtotal for item in self.items)
        self.tax = sum(item.tax for item in self.items)
        self.discount = sum(item.discount for item in self.items)
        self.total = self.subtotal + self.tax - self.discount
        self.balance_due = self.total - self.paid_amount

    def send(self) -> None:
        """Mark the invoice as sent."""
        self.status = InvoiceStatus.SENT

    def record_payment(self, amount: Money) -> None:
        """Record a payment against the invoice."""
        if amount > self.balance_due:
            raise ValueError(f"Payment amount {amount} exceeds balance due {self.balance_due}")

        self.paid_amount += amount
        self.balance_due = self.total - self.paid_amount

        if self.balance_due <= 0:
            self.status = InvoiceStatus.PAID
        else:
            self.status = InvoiceStatus.PARTIALLY_PAID

    def is_overdue(self) -> bool:
        """Check if the invoice is overdue."""
        if self.status in [InvoiceStatus.PAID, InvoiceStatus.CANCELLED, InvoiceStatus.REFUNDED]:
            return False
        if self.due_date is None:
            return False
        return utc_now() > self.due_date

    def __repr__(self) -> str:
        return f"<BillingInvoice(id={self.id}, number={self.invoice_number}, total={self.total})>"


class BillingInvoiceItem(Base):
    __tablename__ = "billing_invoice_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    invoice_id: Mapped[UUID] = mapped_column(
        ForeignKey("billing_invoices.id", ondelete="CASCADE"),
        nullable=False,
        doc="Invoice ID",
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Item description",
    )
    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
        doc="Quantity",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    subtotal: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Subtotal before tax",
    )
    tax: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Tax amount",
    )
    discount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Discount amount",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total amount",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    invoice: Mapped["BillingInvoice"] = relationship(
        back_populates="items",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_billing_invoice_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_billing_invoice_items_unit_price_non_negative"),
        CheckConstraint("subtotal >= 0", name="ck_billing_invoice_items_subtotal_non_negative"),
        CheckConstraint("tax >= 0", name="ck_billing_invoice_items_tax_non_negative"),
        CheckConstraint("discount >= 0", name="ck_billing_invoice_items_discount_non_negative"),
        CheckConstraint("total >= 0", name="ck_billing_invoice_items_total_non_negative"),
        Index("ix_billing_invoice_items_invoice_id", "invoice_id"),
    )

    @classmethod
    def create(
        cls,
        invoice_id: UUID,
        description: str,
        quantity: int,
        unit_price: Money,
        **kwargs: Any,
    ) -> "BillingInvoiceItem":
        """Create a new invoice item instance."""
        return cls(
            invoice_id=invoice_id,
            description=description.strip(),
            quantity=quantity,
            unit_price=unit_price,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals for this item."""
        self.subtotal = self.unit_price * self.quantity
        self.total = self.subtotal + self.tax - self.discount

    def __repr__(self) -> str:
        return f"<BillingInvoiceItem(id={self.id}, total={self.total})>"


class Payment(Base):
    __tablename__ = "billing_payments"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique payment identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    subscription_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="SET NULL"),
        nullable=True,
        doc="Subscription ID",
    )
    invoice_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("billing_invoices.id", ondelete="SET NULL"),
        nullable=True,
        doc="Invoice ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    payment_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique payment number",
    )
    amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Payment amount",
    )
    method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod),
        default=PaymentMethod.CREDIT_CARD,
        nullable=False,
        doc="Payment method",
    )
    status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus),
        default=PaymentStatus.PENDING,
        nullable=False,
        doc="Payment status",
    )
    transaction_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="External transaction ID",
    )
    payment_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Payment date",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    subscription: Mapped[Optional["Subscription"]] = relationship(
        back_populates="payments",
        lazy="selectin",
    )
    invoice: Mapped[Optional["BillingInvoice"]] = relationship(
        back_populates="payments",
        lazy="selectin",
    )
    customer: Mapped["Customer"] = relationship(
        lazy="selectin",
        viewonly=True,
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "payment_number", name="uq_billing_payments_org_number"),
        CheckConstraint("amount > 0", name="ck_billing_payments_amount_positive"),
        Index("ix_billing_payments_organization_id", "organization_id"),
        Index("ix_billing_payments_subscription_id", "subscription_id"),
        Index("ix_billing_payments_invoice_id", "invoice_id"),
        Index("ix_billing_payments_customer_id", "customer_id"),
        Index("ix_billing_payments_payment_number", "payment_number"),
        Index("ix_billing_payments_status", "status"),
        Index("ix_billing_payments_transaction_id", "transaction_id"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        payment_number: str,
        amount: Money,
        **kwargs: Any,
    ) -> "Payment":
        """Create a new payment instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            payment_number=payment_number,
            amount=amount,
            **kwargs,
        )

    def complete(self, transaction_id: Optional[str] = None) -> None:
        """Mark the payment as completed."""
        self.status = PaymentStatus.COMPLETED
        if transaction_id:
            self.transaction_id = transaction_id

    def fail(self, reason: Optional[str] = None) -> None:
        """Mark the payment as failed."""
        self.status = PaymentStatus.FAILED
        if reason:
            if self.metadata_ is None:
                self.metadata_ = {}
            self.metadata_["failure_reason"] = reason

    def refund(self) -> None:
        """Mark the payment as refunded."""
        self.status = PaymentStatus.REFUNDED

    def __repr__(self) -> str:
        return f"<Payment(id={self.id}, number={self.payment_number}, amount={self.amount})>"


class PlanFeature(Base):
    """Plan feature model for subscription plan features."""

    __tablename__ = "plan_features"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique feature identifier",
    )
    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("subscription_plans.id", ondelete="CASCADE"),
        nullable=False,
        doc="Plan ID",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Feature name",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Feature description",
    )
    is_included: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the feature is included",
    )
    limit_value: Mapped[Optional[float]] = mapped_column(
        nullable=True,
        doc="Limit value (if applicable)",
    )
    limit_unit: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        doc="Limit unit (e.g., MB, GB, users)",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    # back_populates target is SubscriptionPlan.plan_features (see that
    # class) — NOT SubscriptionPlan.features, which is a JSON column.
    plan: Mapped["SubscriptionPlan"] = relationship(
        back_populates="plan_features",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("char_length(name) > 0", name="ck_plan_features_name_not_blank"),
        CheckConstraint("limit_value IS NULL OR limit_value >= 0", name="ck_plan_features_limit_value_non_negative"),
        Index("ix_plan_features_plan_id", "plan_id"),
        Index("ix_plan_features_name", "name"),
    )

    @classmethod
    def create(
        cls,
        plan_id: UUID,
        name: str,
        **kwargs: Any,
    ) -> "PlanFeature":
        """Create a new plan feature instance."""
        return cls(
            plan_id=plan_id,
            name=name.strip(),
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<PlanFeature(id={self.id}, name={self.name}, plan_id={self.plan_id})>"
