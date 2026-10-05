"""Customer-facing marketplace schemas."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.common.enums import SalesOrderStatus
from app.modules.payments.enums import PaymentMethod, PaymentProviderCode
from app.modules.payments.schemas import PaymentInitializationResponse, PaymentTransactionResponse, PaymentVerificationResponse


class MarketplaceBusinessResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    description: Optional[str]
    logo_url: Optional[str]

    model_config = {"from_attributes": True}


class MarketplaceProductImageResponse(BaseModel):
    id: UUID
    url: str
    alt_text: Optional[str]
    is_primary: bool
    display_order: int

    model_config = {"from_attributes": True}


class MarketplaceVariantResponse(BaseModel):
    id: UUID
    product_id: UUID
    name: str
    sku: str
    attributes: dict[str, Any]
    image_url: Optional[str]
    price: Optional[Decimal]
    compare_at_price: Optional[Decimal] = None
    currency: str = "USD"
    available_quantity: Optional[int] = None
    in_stock: bool = True
    is_active: bool

    model_config = {"from_attributes": True}


class MarketplaceProductResponse(BaseModel):
    id: UUID
    organization_id: UUID
    business_name: str
    business_slug: str
    category_id: Optional[UUID]
    category_name: Optional[str]
    name: str
    slug: str
    sku: str
    product_type: str
    short_description: Optional[str]
    description: Optional[str]
    brand: Optional[str]
    status: str
    primary_image_url: Optional[str]
    price: Optional[Decimal]
    compare_at_price: Optional[Decimal] = None
    currency: str = "USD"
    available_quantity: Optional[int] = None
    in_stock: bool = True
    published_at: Optional[datetime]
    images: list[MarketplaceProductImageResponse] = Field(default_factory=list)
    variants: list[MarketplaceVariantResponse] = Field(default_factory=list)


class MarketplaceOrderItemCreateRequest(BaseModel):
    product_id: UUID
    variant_id: Optional[UUID] = None
    quantity: int = Field(..., gt=0, le=1000)


class MarketplaceOrderCreateRequest(BaseModel):
    organization_id: UUID
    items: list[MarketplaceOrderItemCreateRequest] = Field(..., min_length=1, max_length=100)
    currency: str = Field("USD", min_length=3, max_length=3)
    shipping_address: Optional[dict[str, Any]] = None
    billing_address: Optional[dict[str, Any]] = None
    shipping_method: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=1000)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        currency = value.strip().upper()
        if len(currency) != 3 or not currency.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code")
        return currency


class MarketplaceCheckoutRequest(MarketplaceOrderCreateRequest):
    payment_method: PaymentMethod = PaymentMethod.CARD
    provider: Optional[PaymentProviderCode] = None
    callback_url: Optional[str] = None


class MarketplaceOrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    product_name: Optional[str]
    product_sku: Optional[str]
    variant_name: Optional[str]
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total: Decimal

    model_config = {"from_attributes": True}


class MarketplaceOrderResponse(BaseModel):
    id: UUID
    organization_id: UUID
    business_name: Optional[str]
    order_number: str
    status: SalesOrderStatus
    order_date: datetime
    currency: str
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    total: Decimal
    paid_amount: Decimal
    balance_due: Decimal
    shipping_address: Optional[dict[str, Any]]
    billing_address: Optional[dict[str, Any]]
    shipping_method: Optional[str]
    tracking_number: Optional[str]
    notes: Optional[str]
    items: list[MarketplaceOrderItemResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MarketplaceCheckoutResponse(BaseModel):
    order: MarketplaceOrderResponse
    payment: PaymentTransactionResponse
    initialization: PaymentInitializationResponse


class MarketplacePaymentVerificationResponse(BaseModel):
    order: MarketplaceOrderResponse
    payment: PaymentTransactionResponse
    verification: "PaymentVerificationResponse"
