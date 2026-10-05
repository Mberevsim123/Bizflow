"""Provider abstraction for external payment gateways."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Mapping, Protocol

from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentRefundStatus, PaymentStatus


@dataclass(frozen=True)
class ProviderCustomer:
    email: str | None = None
    name: str | None = None
    phone: str | None = None


@dataclass(frozen=True)
class PaymentInitializationRequest:
    reference: str
    amount: Decimal
    currency: str
    method: PaymentMethod
    customer: ProviderCustomer = field(default_factory=ProviderCustomer)
    callback_url: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    settlement_config: dict[str, Any] | None = None


@dataclass(frozen=True)
class PaymentInitializationResult:
    provider: PaymentProviderCode
    provider_reference: str | None
    checkout_url: str | None = None
    authorization_code: str | None = None
    bank_name: str | None = None
    account_number: str | None = None
    account_name: str | None = None
    expires_at: datetime | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PaymentVerificationResult:
    provider: PaymentProviderCode
    provider_reference: str
    internal_reference: str
    status: PaymentStatus
    amount: Decimal
    currency: str
    paid_at: datetime | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PaymentRefundResult:
    provider: PaymentProviderCode
    refund_reference: str
    provider_reference: str | None
    internal_reference: str
    status: PaymentRefundStatus
    amount: Decimal
    currency: str
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class NormalizedWebhookEvent:
    provider: PaymentProviderCode
    event_id: str
    event_type: str
    internal_reference: str | None
    provider_reference: str | None
    status: PaymentStatus | None = None
    amount: Decimal | None = None
    currency: str | None = None
    occurred_at: datetime | None = None
    raw: dict[str, Any] = field(default_factory=dict)


class PaymentProvider(Protocol):
    """Gateway adapter contract. Implementations must never leak raw provider formats."""

    code: PaymentProviderCode

    async def initialize_payment(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        ...

    async def verify_payment(self, reference: str) -> PaymentVerificationResult:
        ...

    async def initialize_bank_transfer(self, request: PaymentInitializationRequest) -> PaymentInitializationResult:
        ...

    async def refund_payment(self, reference: str, amount: Decimal | None = None) -> PaymentRefundResult:
        ...

    async def verify_webhook(self, headers: Mapping[str, str], body: bytes) -> NormalizedWebhookEvent:
        ...

    async def get_transaction(self, reference: str) -> PaymentVerificationResult:
        ...

    async def create_or_register_merchant_account(self, data: dict[str, Any]) -> dict[str, Any]:
        ...

    async def resolve_settlement_configuration(self, data: dict[str, Any]) -> dict[str, Any]:
        ...
