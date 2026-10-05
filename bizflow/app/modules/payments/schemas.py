"""Payments module Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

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


class PaymentTransactionCreateRequest(BaseModel):
    organization_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    order_id: Optional[UUID] = None
    subscription_id: Optional[UUID] = None
    billing_invoice_id: Optional[UUID] = None
    provider: PaymentProviderCode
    payment_method: PaymentMethod
    payment_purpose: PaymentPurpose
    amount: Decimal = Field(..., gt=0, max_digits=19, decimal_places=4)
    currency: str = Field(..., min_length=3, max_length=3)
    metadata: Optional[dict[str, Any]] = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()

    @model_validator(mode="after")
    def validate_purpose_reference(self) -> "PaymentTransactionCreateRequest":
        if self.payment_purpose == PaymentPurpose.COMMERCE_ORDER and self.order_id is None:
            raise ValueError("order_id is required for commerce order payments")
        if self.payment_purpose == PaymentPurpose.BIZFLOW_SUBSCRIPTION and not (self.subscription_id or self.billing_invoice_id):
            raise ValueError("subscription_id or billing_invoice_id is required for subscription payments")
        return self


class PaymentTransactionResponse(BaseModel):
    id: UUID
    organization_id: Optional[UUID]
    user_id: Optional[UUID]
    order_id: Optional[UUID]
    subscription_id: Optional[UUID]
    billing_invoice_id: Optional[UUID]
    provider: PaymentProviderCode
    provider_reference: Optional[str]
    internal_reference: str
    payment_method: PaymentMethod
    payment_purpose: PaymentPurpose
    amount: Decimal
    currency: str
    status: PaymentStatus
    metadata: Optional[dict[str, Any]] = Field(None, validation_alias="metadata_")
    paid_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PaymentAttemptResponse(BaseModel):
    id: UUID
    transaction_id: UUID
    provider: PaymentProviderCode
    provider_reference: Optional[str]
    status: PaymentStatus
    failure_code: Optional[str]
    failure_message: Optional[str]
    attempt_number: int
    metadata: Optional[dict[str, Any]] = Field(None, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PaymentTransactionDetailResponse(PaymentTransactionResponse):
    attempts: list[PaymentAttemptResponse] = Field(default_factory=list)


class PaymentProviderCustomerRequest(BaseModel):
    email: Optional[str] = None
    name: Optional[str] = None
    phone: Optional[str] = None


class PaymentInitializeRequest(BaseModel):
    customer: PaymentProviderCustomerRequest = Field(default_factory=PaymentProviderCustomerRequest)
    callback_url: Optional[str] = None


class PaymentInitializationResponse(BaseModel):
    provider: PaymentProviderCode
    provider_reference: Optional[str]
    checkout_url: Optional[str] = None
    authorization_code: Optional[str] = None
    bank_name: Optional[str] = None
    account_number: Optional[str] = None
    account_name: Optional[str] = None
    expires_at: Optional[datetime] = None


class PaymentVerificationResponse(BaseModel):
    provider: PaymentProviderCode
    provider_reference: str
    internal_reference: str
    status: PaymentStatus
    amount: Decimal
    currency: str
    paid_at: Optional[datetime] = None


class PaymentWebhookProcessResponse(BaseModel):
    provider: PaymentProviderCode
    event_id: str
    event_type: str
    duplicate: bool = False
    processed: bool = True
    transaction_id: Optional[UUID] = None
    internal_reference: Optional[str] = None
    status: Optional[PaymentStatus] = None
    message: str


class PaymentRefundRequest(BaseModel):
    amount: Optional[Decimal] = Field(None, gt=0, max_digits=19, decimal_places=4)
    reason: Optional[str] = Field(None, max_length=255)


class PaymentRefundResponse(BaseModel):
    id: UUID
    transaction_id: UUID
    organization_id: Optional[UUID]
    provider: PaymentProviderCode
    refund_reference: str
    provider_reference: Optional[str]
    amount: Decimal
    currency: str
    status: PaymentRefundStatus
    reason: Optional[str]
    metadata: Optional[dict[str, Any]] = Field(None, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PaymentReconciliationRunRequest(BaseModel):
    provider: Optional[PaymentProviderCode] = None
    limit: int = Field(100, ge=1, le=500)


class PaymentReconciliationRunResponse(BaseModel):
    id: UUID
    organization_id: UUID
    provider: Optional[PaymentProviderCode]
    status: ReconciliationStatus
    checked_count: int
    updated_count: int
    failed_count: int
    started_at: datetime
    completed_at: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(None, validation_alias="metadata_")

    model_config = {"from_attributes": True, "populate_by_name": True}


class OrganizationPaymentOnboardingRequest(BaseModel):
    provider: PaymentProviderCode
    currency: str = Field("NGN", min_length=3, max_length=3)
    business_name: str = Field(..., min_length=2, max_length=150)
    bank_code: str = Field(..., min_length=2, max_length=30)
    account_number: str = Field(..., min_length=5, max_length=40)
    contact_email: Optional[str] = Field(None, max_length=255)
    contact_name: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=40)
    country: str = Field("NG", min_length=2, max_length=2)
    split_type: Optional[str] = Field("percentage", max_length=30)
    split_value: Optional[Decimal] = Field(Decimal("0"), ge=0, max_digits=9, decimal_places=4)
    percentage_charge: Optional[Decimal] = Field(Decimal("0"), ge=0, max_digits=9, decimal_places=4)
    enabled_payment_methods: list[PaymentMethod] = Field(default_factory=lambda: [PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER])
    is_active: bool = True
    metadata: Optional[dict[str, Any]] = None

    @field_validator("currency")
    @classmethod
    def normalize_onboarding_currency(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        return value.strip().upper()


class OrganizationPaymentConfigRefreshRequest(BaseModel):
    provider: PaymentProviderCode
    currency: str = Field(..., min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_refresh_currency(cls, value: str) -> str:
        return value.strip().upper()


class OrganizationPaymentConfigUpsertRequest(BaseModel):
    provider: PaymentProviderCode
    provider_merchant_id: Optional[str] = Field(None, max_length=150)
    subaccount_id: Optional[str] = Field(None, max_length=150)
    settlement_status: SettlementStatus = SettlementStatus.PENDING
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    currency: str = Field(..., min_length=3, max_length=3)
    enabled_payment_methods: list[PaymentMethod] = Field(default_factory=lambda: [PaymentMethod.CARD, PaymentMethod.BANK_TRANSFER])
    is_active: bool = True
    metadata: Optional[dict[str, Any]] = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()


class OrganizationPaymentConfigResponse(BaseModel):
    id: UUID
    organization_id: UUID
    provider: PaymentProviderCode
    provider_merchant_id: Optional[str]
    subaccount_id: Optional[str]
    settlement_status: SettlementStatus
    verification_status: VerificationStatus
    currency: str
    enabled_payment_methods: list[PaymentMethod]
    is_active: bool
    metadata: Optional[dict[str, Any]] = Field(None, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}
