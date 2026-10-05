"""Billing module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.modules.billing.enums import (
    SubscriptionStatus,
    BillingPeriod,
    InvoiceStatus,
    PaymentStatus,
    PaymentMethod,
    UsageUnit,
)
from app.modules.payments.enums import PaymentMethod as ExternalPaymentMethod, PaymentProviderCode
from app.modules.payments.schemas import PaymentInitializationResponse, PaymentTransactionResponse, PaymentVerificationResponse

_MONEY_KWARGS = {"max_digits": 19, "decimal_places": 4}
_METADATA_FIELD = Field(
    None,
    validation_alias=AliasChoices("metadata", "metadata_"),
    serialization_alias="metadata",
    description="Additional metadata",
)


def _strip_required(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value cannot be blank")
    return cleaned


def _strip_optional(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    cleaned = value.strip()
    return cleaned or None


def _normalize_slug(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    import re
    slug = re.sub(r"-+", "-", re.sub(r"[^a-zA-Z0-9-]", "", value.strip().lower().replace(" ", "-"))).strip("-")
    return slug or "plan"


def _normalize_currency(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    currency = value.strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ValueError("Currency must be a 3-letter ISO code")
    return currency


def _optional_tz_aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value


# ===== Subscription Plan Schemas =====

class PlanFeatureResponse(BaseModel):
    """Plan feature response schema."""

    name: str
    description: Optional[str]
    included: bool
    limit: Optional[float]


class SubscriptionPlanCreateRequest(BaseModel):
    """Subscription plan creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Plan name")
    slug: Optional[str] = Field(None, min_length=1, max_length=100, description="URL-friendly identifier")
    description: Optional[str] = Field(None, max_length=1000, description="Plan description")
    price: Decimal = Field(Decimal("0"), ge=0, **_MONEY_KWARGS, description="Plan price")
    billing_period: BillingPeriod = Field(BillingPeriod.MONTHLY, description="Billing period")
    trial_days: int = Field(0, ge=0, description="Trial period in days")
    is_active: bool = Field(True, description="Whether the plan is active")
    is_default: bool = Field(False, description="Whether this is the default plan")
    features: Optional[list[dict[str, Any]]] = Field(None, description="Plan features")
    limits: Optional[dict[str, Any]] = Field(None, description="Usage limits")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_name = field_validator("name", mode="before")(_strip_required)
    _normalize_slug = field_validator("slug", mode="before")(_normalize_slug)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)


class SubscriptionPlanUpdateRequest(BaseModel):
    """Subscription plan update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Plan name")
    description: Optional[str] = Field(None, max_length=1000, description="Plan description")
    price: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Plan price")
    billing_period: Optional[BillingPeriod] = Field(None, description="Billing period")
    trial_days: Optional[int] = Field(None, ge=0, description="Trial period in days")
    is_active: Optional[bool] = Field(None, description="Whether the plan is active")
    is_default: Optional[bool] = Field(None, description="Whether this is the default plan")
    features: Optional[list[dict[str, Any]]] = Field(None, description="Plan features")
    limits: Optional[dict[str, Any]] = Field(None, description="Usage limits")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_name = field_validator("name", mode="before")(_strip_optional)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)


class SubscriptionPlanResponse(BaseModel):
    """Subscription plan response schema."""

    id: UUID
    organization_id: UUID
    name: str
    slug: str
    description: Optional[str]
    price: Decimal
    billing_period: BillingPeriod
    trial_days: int
    is_active: bool
    is_default: bool
    features: list[dict[str, Any]]
    limits: dict[str, Any]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SubscriptionPlanDetailResponse(SubscriptionPlanResponse):
    """Detailed subscription plan response with subscriptions count."""

    subscription_count: Optional[int] = None


# ===== Subscription Schemas =====

class SubscriptionCreateRequest(BaseModel):
    """Subscription creation request schema."""

    plan_id: UUID = Field(..., description="Plan ID")
    customer_id: UUID = Field(..., description="Customer ID")
    start_date: Optional[datetime] = Field(None, description="Start date")
    trial_end_date: Optional[datetime] = Field(None, description="Trial end date")
    auto_renew: bool = Field(True, description="Whether to auto-renew")
    billing_day: int = Field(1, ge=1, le=28, description="Day of month for billing")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    discount: float = Field(0, ge=0, le=100, description="Discount percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)
    _validate_start_date = field_validator("start_date")(_optional_tz_aware)
    _validate_trial_end_date = field_validator("trial_end_date")(_optional_tz_aware)


class SubscriptionUpdateRequest(BaseModel):
    """Subscription update request schema."""

    plan_id: Optional[UUID] = Field(None, description="Plan ID")
    auto_renew: Optional[bool] = Field(None, description="Whether to auto-renew")
    billing_day: Optional[int] = Field(None, ge=1, le=28, description="Day of month for billing")
    discount: Optional[float] = Field(None, ge=0, le=100, description="Discount percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD


class SubscriptionResponse(BaseModel):
    """Subscription response schema."""

    id: UUID
    organization_id: UUID
    plan_id: UUID
    customer_id: UUID
    status: SubscriptionStatus
    start_date: datetime
    end_date: Optional[datetime]
    trial_end_date: Optional[datetime]
    cancelled_at: Optional[datetime]
    auto_renew: bool
    billing_day: int
    currency: str
    discount: float
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    plan_name: Optional[str] = None
    plan_price: Optional[Decimal] = None
    customer_name: Optional[str] = None

    model_config = {"from_attributes": True}


class SubscriptionDetailResponse(SubscriptionResponse):
    """Detailed subscription response with usage and invoices."""

    usage: list["SubscriptionUsageResponse"] = Field(default_factory=list)
    invoices: list["BillingInvoiceResponse"] = Field(default_factory=list)
    is_active: Optional[bool] = None
    days_remaining: Optional[int] = None
    days_in_trial: Optional[int] = None


class SubscriptionUsageResponse(BaseModel):
    """Subscription usage response schema."""

    id: UUID
    subscription_id: UUID
    metric: str
    value: float
    unit: UsageUnit
    period_start: datetime
    period_end: datetime
    limit: Optional[float]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Computed fields
    percentage_used: Optional[float] = None
    is_exceeded: Optional[bool] = None

    model_config = {"from_attributes": True}


class SubscriptionUsageReportRequest(BaseModel):
    """Subscription usage report request schema."""

    subscription_id: UUID = Field(..., description="Subscription ID")
    start_date: Optional[datetime] = Field(None, description="Start date")
    end_date: Optional[datetime] = Field(None, description="End date")

    _validate_start_date = field_validator("start_date")(_optional_tz_aware)
    _validate_end_date = field_validator("end_date")(_optional_tz_aware)

    @model_validator(mode="after")
    def validate_period(self) -> "SubscriptionUsageReportRequest":
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


# ===== Invoice Schemas =====

class BillingInvoiceItemCreateRequest(BaseModel):
    """Invoice item creation request schema."""

    description: str = Field(..., min_length=1, max_length=500, description="Item description")
    quantity: int = Field(1, ge=1, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Unit price")
    tax: Decimal = Field(Decimal("0"), ge=0, **_MONEY_KWARGS, description="Tax amount")
    discount: Decimal = Field(Decimal("0"), ge=0, **_MONEY_KWARGS, description="Discount amount")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_description = field_validator("description", mode="before")(_strip_required)


class BillingInvoiceCreateRequest(BaseModel):
    """Invoice creation request schema."""

    customer_id: UUID = Field(..., description="Customer ID")
    subscription_id: Optional[UUID] = Field(None, description="Subscription ID")
    due_date: Optional[datetime] = Field(None, description="Due date")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[BillingInvoiceItemCreateRequest] = Field(..., min_length=1, description="Invoice items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_due_date = field_validator("due_date")(_optional_tz_aware)


class BillingInvoiceItemResponse(BaseModel):
    """Invoice item response schema."""

    id: UUID
    invoice_id: UUID
    description: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    tax: Decimal
    discount: Decimal
    total: Decimal
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    model_config = {"from_attributes": True}


class BillingInvoiceResponse(BaseModel):
    """Invoice response schema."""

    id: UUID
    organization_id: UUID
    subscription_id: Optional[UUID]
    customer_id: UUID
    invoice_number: str
    status: InvoiceStatus
    invoice_date: datetime
    due_date: Optional[datetime]
    subtotal: Decimal
    tax: Decimal
    discount: Decimal
    total: Decimal
    paid_amount: Decimal
    balance_due: Decimal
    currency: str
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    items: list[BillingInvoiceItemResponse] = Field(default_factory=list)
    customer_name: Optional[str] = None
    is_overdue: Optional[bool] = None

    model_config = {"from_attributes": True}


class BillingInvoiceDetailResponse(BillingInvoiceResponse):
    """Detailed invoice response with payments."""

    payments: list["PaymentResponse"] = Field(default_factory=list)


# ===== Payment Schemas =====

class PaymentRequest(BaseModel):
    """Payment request schema."""

    invoice_id: UUID = Field(..., description="Invoice ID")
    amount: Decimal = Field(..., gt=0, description="Payment amount")
    method: PaymentMethod = Field(PaymentMethod.CREDIT_CARD, description="Payment method")
    transaction_id: Optional[str] = Field(None, max_length=255, description="External transaction ID")
    payment_date: Optional[datetime] = Field(None, description="Payment date")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_transaction_id = field_validator("transaction_id", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_payment_date = field_validator("payment_date")(_optional_tz_aware)


class ExternalInvoicePaymentInitializeRequest(BaseModel):
    """Initialize an external provider payment for a billing invoice."""

    payment_method: ExternalPaymentMethod = ExternalPaymentMethod.CARD
    provider: Optional[PaymentProviderCode] = None
    callback_url: Optional[str] = Field(None, max_length=1000)


class ExternalInvoicePaymentInitializeResponse(BaseModel):
    """External billing invoice payment initialization response."""

    invoice: "BillingInvoiceResponse"
    payment: PaymentTransactionResponse
    initialization: PaymentInitializationResponse


class ExternalInvoicePaymentVerificationResponse(BaseModel):
    """External billing invoice payment verification response."""

    invoice: "BillingInvoiceResponse"
    payment: PaymentTransactionResponse
    verification: PaymentVerificationResponse


class PaymentResponse(BaseModel):
    """Payment response schema."""

    id: UUID
    organization_id: UUID
    subscription_id: Optional[UUID]
    invoice_id: Optional[UUID]
    customer_id: UUID
    payment_number: str
    amount: Decimal
    method: PaymentMethod
    status: PaymentStatus
    transaction_id: Optional[str]
    payment_date: datetime
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    invoice_number: Optional[str] = None
    customer_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ===== Summary Schemas =====

class SubscriptionSummaryResponse(BaseModel):
    """Subscription summary response schema."""

    total_subscriptions: int
    active_subscriptions: int
    trial_subscriptions: int
    cancelled_subscriptions: int
    total_revenue: Decimal
    monthly_recurring_revenue: Decimal
    annual_recurring_revenue: Decimal
    by_plan: list[dict[str, Any]]
    by_status: list[dict[str, Any]]


class UsageLimitResponse(BaseModel):
    """Usage limit response schema."""

    metric: str
    current_usage: float
    limit: Optional[float]
    percentage_used: float
    is_exceeded: bool
    unit: str
    period_start: datetime
    period_end: datetime


# Forward references
SubscriptionDetailResponse.model_rebuild()
BillingInvoiceDetailResponse.model_rebuild()
