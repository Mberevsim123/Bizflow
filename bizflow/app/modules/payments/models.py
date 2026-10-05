"""Payments module SQLAlchemy ORM models."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, JSON, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import Money, PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.payments.enums import (
    PaymentMethod,
    PaymentProviderCode,
    PaymentPurpose,
    PaymentRefundStatus,
    PaymentStatus,
    ReconciliationStatus,
    SettlementStatus,
    VerificationStatus,
)

if TYPE_CHECKING:
    from app.modules.billing.models import BillingInvoice, Subscription
    from app.modules.identity.models import User
    from app.modules.organization.models import Organization
    from app.modules.sales.models import SalesOrder


PROVIDER_VALUES = tuple(item.value for item in PaymentProviderCode)
PURPOSE_VALUES = tuple(item.value for item in PaymentPurpose)
METHOD_VALUES = tuple(item.value for item in PaymentMethod)
STATUS_VALUES = tuple(item.value for item in PaymentStatus)
REFUND_STATUS_VALUES = tuple(item.value for item in PaymentRefundStatus)
RECONCILIATION_STATUS_VALUES = tuple(item.value for item in ReconciliationStatus)
SETTLEMENT_STATUS_VALUES = tuple(item.value for item in SettlementStatus)
VERIFICATION_STATUS_VALUES = tuple(item.value for item in VerificationStatus)


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    order_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("sales_orders.id", ondelete="SET NULL"), nullable=True)
    subscription_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("subscriptions.id", ondelete="SET NULL"), nullable=True)
    billing_invoice_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("billing_invoices.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    internal_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False)
    payment_purpose: Mapped[str] = mapped_column(String(40), nullable=False)
    amount: Mapped[Money] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default=PaymentStatus.PENDING.value, nullable=False)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSON, nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    organization: Mapped[Optional["Organization"]] = relationship(lazy="selectin", viewonly=True)
    user: Mapped[Optional["User"]] = relationship(lazy="selectin", viewonly=True)
    order: Mapped[Optional["SalesOrder"]] = relationship(lazy="selectin", viewonly=True)
    subscription: Mapped[Optional["Subscription"]] = relationship(lazy="selectin", viewonly=True)
    billing_invoice: Mapped[Optional["BillingInvoice"]] = relationship(lazy="selectin", viewonly=True)
    attempts: Mapped[list["PaymentAttempt"]] = relationship(back_populates="transaction", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_transactions_amount_positive"),
        CheckConstraint("char_length(currency) = 3", name="ck_payment_transactions_currency_length"),
        CheckConstraint(f"provider IN {PROVIDER_VALUES}", name="ck_payment_transactions_provider_valid"),
        CheckConstraint(f"payment_method IN {METHOD_VALUES}", name="ck_payment_transactions_method_valid"),
        CheckConstraint(f"payment_purpose IN {PURPOSE_VALUES}", name="ck_payment_transactions_purpose_valid"),
        CheckConstraint(f"status IN {STATUS_VALUES}", name="ck_payment_transactions_status_valid"),
        UniqueConstraint("internal_reference", name="uq_payment_transactions_internal_reference"),
        UniqueConstraint("provider", "provider_reference", name="uq_payment_transactions_provider_reference"),
        Index("ix_payment_transactions_organization_id", "organization_id"),
        Index("ix_payment_transactions_user_id", "user_id"),
        Index("ix_payment_transactions_order_id", "order_id"),
        Index("ix_payment_transactions_subscription_id", "subscription_id"),
        Index("ix_payment_transactions_status", "status"),
        Index("ix_payment_transactions_purpose_status", "payment_purpose", "status"),
        Index("ix_payment_transactions_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        *,
        provider: PaymentProviderCode,
        internal_reference: str,
        payment_method: PaymentMethod,
        payment_purpose: PaymentPurpose,
        amount: Decimal,
        currency: str,
        **kwargs: Any,
    ) -> "PaymentTransaction":
        return cls(
            provider=provider.value,
            internal_reference=internal_reference,
            payment_method=payment_method.value,
            payment_purpose=payment_purpose.value,
            amount=amount,
            currency=currency.upper(),
            **kwargs,
        )

    def mark_processing(self, provider_reference: str | None = None) -> None:
        self.status = PaymentStatus.PROCESSING.value
        if provider_reference:
            self.provider_reference = provider_reference

    def mark_success(self, provider_reference: str | None = None) -> None:
        self.status = PaymentStatus.SUCCESS.value
        self.paid_at = self.paid_at or utc_now()
        if provider_reference:
            self.provider_reference = provider_reference

    def mark_failed(self) -> None:
        self.status = PaymentStatus.FAILED.value

    def mark_refunded(self, partial: bool = False) -> None:
        self.status = PaymentStatus.PARTIALLY_REFUNDED.value if partial else PaymentStatus.REFUNDED.value


class PaymentAttempt(Base):
    __tablename__ = "payment_attempts"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    transaction_id: Mapped[UUID] = mapped_column(ForeignKey("payment_transactions.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default=PaymentStatus.PENDING.value, nullable=False)
    failure_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    failure_message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    attempt_number: Mapped[int] = mapped_column(default=1, nullable=False)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    transaction: Mapped[PaymentTransaction] = relationship(back_populates="attempts")

    __table_args__ = (
        CheckConstraint("attempt_number >= 1", name="ck_payment_attempts_attempt_number_positive"),
        CheckConstraint(f"provider IN {PROVIDER_VALUES}", name="ck_payment_attempts_provider_valid"),
        CheckConstraint(f"status IN {STATUS_VALUES}", name="ck_payment_attempts_status_valid"),
        Index("ix_payment_attempts_transaction_id", "transaction_id"),
        Index("ix_payment_attempts_provider_reference", "provider_reference"),
    )


class PaymentProviderEvent(Base):
    __tablename__ = "payment_provider_events"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    transaction_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("payment_transactions.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_event_id: Mapped[str] = mapped_column(String(180), nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    internal_reference: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        CheckConstraint(f"provider IN {PROVIDER_VALUES}", name="ck_payment_provider_events_provider_valid"),
        UniqueConstraint("provider", "provider_event_id", name="uq_payment_provider_events_provider_event"),
        Index("ix_payment_provider_events_transaction_id", "transaction_id"),
        Index("ix_payment_provider_events_reference", "internal_reference"),
    )


class PaymentRefund(Base):
    __tablename__ = "payment_refunds"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    transaction_id: Mapped[UUID] = mapped_column(ForeignKey("payment_transactions.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    refund_reference: Mapped[str] = mapped_column(String(100), nullable=False)
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    amount: Mapped[Money] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default=PaymentRefundStatus.PENDING.value, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    transaction: Mapped["PaymentTransaction"] = relationship(lazy="selectin", viewonly=True)
    organization: Mapped[Optional["Organization"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_refunds_amount_positive"),
        CheckConstraint("char_length(currency) = 3", name="ck_payment_refunds_currency_length"),
        CheckConstraint(f"provider IN {PROVIDER_VALUES}", name="ck_payment_refunds_provider_valid"),
        CheckConstraint(f"status IN {REFUND_STATUS_VALUES}", name="ck_payment_refunds_status_valid"),
        UniqueConstraint("provider", "refund_reference", name="uq_payment_refunds_provider_reference"),
        Index("ix_payment_refunds_transaction_id", "transaction_id"),
        Index("ix_payment_refunds_organization_id", "organization_id"),
        Index("ix_payment_refunds_status", "status"),
    )


class PaymentReconciliationRun(Base):
    __tablename__ = "payment_reconciliation_runs"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default=ReconciliationStatus.RUNNING.value, nullable=False)
    checked_count: Mapped[int] = mapped_column(default=0, nullable=False)
    updated_count: Mapped[int] = mapped_column(default=0, nullable=False)
    failed_count: Mapped[int] = mapped_column(default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSON, nullable=True)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("checked_count >= 0", name="ck_payment_reconciliation_checked_non_negative"),
        CheckConstraint("updated_count >= 0", name="ck_payment_reconciliation_updated_non_negative"),
        CheckConstraint("failed_count >= 0", name="ck_payment_reconciliation_failed_non_negative"),
        CheckConstraint(f"provider IS NULL OR provider IN {PROVIDER_VALUES}", name="ck_payment_reconciliation_provider_valid"),
        CheckConstraint(f"status IN {RECONCILIATION_STATUS_VALUES}", name="ck_payment_reconciliation_status_valid"),
        Index("ix_payment_reconciliation_runs_organization_id", "organization_id"),
        Index("ix_payment_reconciliation_runs_status", "status"),
        Index("ix_payment_reconciliation_runs_started_at", "started_at"),
    )


class OrganizationPaymentConfig(Base):
    __tablename__ = "organization_payment_configs"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_merchant_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    subaccount_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    settlement_status: Mapped[str] = mapped_column(String(40), default=SettlementStatus.PENDING.value, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default=VerificationStatus.UNVERIFIED.value, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    enabled_payment_methods: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("char_length(currency) = 3", name="ck_org_payment_configs_currency_length"),
        CheckConstraint(f"provider IN {PROVIDER_VALUES}", name="ck_org_payment_configs_provider_valid"),
        CheckConstraint(f"settlement_status IN {SETTLEMENT_STATUS_VALUES}", name="ck_org_payment_configs_settlement_status_valid"),
        CheckConstraint(f"verification_status IN {VERIFICATION_STATUS_VALUES}", name="ck_org_payment_configs_verification_status_valid"),
        UniqueConstraint("organization_id", "provider", "currency", name="uq_org_payment_configs_org_provider_currency"),
        Index("ix_org_payment_configs_organization_id", "organization_id"),
        Index("ix_org_payment_configs_provider_active", "provider", "is_active"),
    )
