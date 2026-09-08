"""Sales module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.common.enums import SalesOrderStatus, InvoiceStatus
from app.common.enums import (
    SalesQuotationStatus,
    FulfillmentStatus,
    DiscountType,
)

_MONEY_KWARGS = {"max_digits": 19, "decimal_places": 4}
_METADATA_FIELD = Field(
    None,
    validation_alias=AliasChoices("metadata", "metadata_"),
    serialization_alias="metadata",
    description="Additional metadata",
)


def _strip_optional(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    cleaned = value.strip()
    return cleaned or None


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


def _validate_percentage_discount(discount_type: DiscountType | None, discount_value: Decimal | None) -> None:
    if discount_type == DiscountType.PERCENTAGE and discount_value is not None and discount_value > 100:
        raise ValueError("Percentage discount cannot exceed 100")


# ============================================================================
# Sales Quotation Schemas
# ============================================================================

class SalesQuotationItemCreateRequest(BaseModel):
    """Sales quotation item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @model_validator(mode="after")
    def validate_discount_amount(self) -> "SalesQuotationItemCreateRequest":
        _validate_percentage_discount(self.discount_type, self.discount_value)
        return self


class SalesQuotationCreateRequest(BaseModel):
    """Sales quotation creation request schema."""

    customer_id: UUID = Field(..., description="Customer ID")
    valid_until: Optional[datetime] = Field(None, description="Expiration date")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    terms: Optional[str] = Field(None, max_length=1000, description="Terms and conditions")
    items: list[SalesQuotationItemCreateRequest] = Field(..., min_length=1, description="Quotation items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)
    _normalize_notes = field_validator("notes", "terms", mode="before")(_strip_optional)
    _validate_valid_until = field_validator("valid_until")(_optional_tz_aware)


class SalesQuotationUpdateRequest(BaseModel):
    """Sales quotation update request schema."""

    valid_until: Optional[datetime] = Field(None, description="Expiration date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    terms: Optional[str] = Field(None, max_length=1000, description="Terms and conditions")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_notes = field_validator("notes", "terms", mode="before")(_strip_optional)
    _validate_valid_until = field_validator("valid_until")(_optional_tz_aware)


class SalesQuotationItemResponse(BaseModel):
    """Sales quotation item response schema."""

    id: UUID
    quotation_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    unit_price: Decimal
    discount_type: Optional[DiscountType]
    discount_value: Optional[Decimal]
    tax_rate: Optional[Decimal]
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class SalesQuotationResponse(BaseModel):
    """Sales quotation response schema."""

    id: UUID
    organization_id: UUID
    customer_id: UUID
    quotation_number: str
    status: SalesQuotationStatus
    valid_until: Optional[datetime]
    currency: str
    exchange_rate: Optional[Decimal]
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    total: Decimal
    notes: Optional[str]
    terms: Optional[str]
    created_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    converted_order_id: Optional[UUID]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    customer_name: Optional[str] = None
    items: list[SalesQuotationItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None
    is_expired: Optional[bool] = None

    model_config = {"from_attributes": True}


class SalesQuotationConvertRequest(BaseModel):
    """Sales quotation conversion request schema."""

    notes: Optional[str] = Field(None, max_length=1000, description="Order notes")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")

    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)


# ============================================================================
# Sales Order Schemas
# ============================================================================

class SalesOrderItemCreateRequest(BaseModel):
    """Sales order item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @model_validator(mode="after")
    def validate_discount_amount(self) -> "SalesOrderItemCreateRequest":
        _validate_percentage_discount(self.discount_type, self.discount_value)
        return self


class SalesOrderCreateRequest(BaseModel):
    """Sales order creation request schema."""

    customer_id: UUID = Field(..., description="Customer ID")
    order_date: Optional[datetime] = Field(None, description="Order date")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[SalesOrderItemCreateRequest] = Field(..., min_length=1, description="Order items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)
    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_order_date = field_validator("order_date")(_optional_tz_aware)


class SalesOrderUpdateRequest(BaseModel):
    """Sales order update request schema."""

    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)


class SalesOrderItemResponse(BaseModel):
    """Sales order item response schema."""

    id: UUID
    order_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    quantity_shipped: int
    quantity_invoiced: int
    unit_price: Decimal
    discount_type: Optional[DiscountType]
    discount_value: Optional[Decimal]
    tax_rate: Optional[Decimal]
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    remaining_to_ship: Optional[int] = None
    remaining_to_invoice: Optional[int] = None

    model_config = {"from_attributes": True}


class SalesOrderResponse(BaseModel):
    """Sales order response schema."""

    id: UUID
    organization_id: UUID
    customer_id: UUID
    order_number: str
    status: SalesOrderStatus
    order_date: datetime
    currency: str
    exchange_rate: Optional[Decimal]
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
    created_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    customer_name: Optional[str] = None
    items: list[SalesOrderItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None
    is_fully_paid: Optional[bool] = None
    is_fully_shipped: Optional[bool] = None

    model_config = {"from_attributes": True}


class SalesOrderDetailResponse(SalesOrderResponse):
    """Detailed sales order response with relationships."""

    invoices: list["InvoiceResponse"] = Field(default_factory=list)
    fulfillments: list["OrderFulfillmentResponse"] = Field(default_factory=list)


class SalesOrderStatusUpdateRequest(BaseModel):
    """Sales order status update request schema."""

    status: SalesOrderStatus = Field(..., description="New order status")
    notes: Optional[str] = Field(None, max_length=500, description="Status change notes")

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)


# ============================================================================
# Invoice Schemas
# ============================================================================

class InvoiceItemCreateRequest(BaseModel):
    """Invoice item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @model_validator(mode="after")
    def validate_discount_amount(self) -> "InvoiceItemCreateRequest":
        _validate_percentage_discount(self.discount_type, self.discount_value)
        return self


class InvoiceCreateRequest(BaseModel):
    """Invoice creation request schema."""

    due_date: Optional[datetime] = Field(None, description="Due date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")

    model_config = {"extra": "forbid"}

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_due_date = field_validator("due_date")(_optional_tz_aware)


class InvoiceItemResponse(BaseModel):
    """Invoice item response schema."""

    id: UUID
    invoice_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    unit_price: Decimal
    discount_type: Optional[DiscountType]
    discount_value: Optional[Decimal]
    tax_rate: Optional[Decimal]
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class InvoiceResponse(BaseModel):
    """Invoice response schema."""

    id: UUID
    organization_id: UUID
    customer_id: UUID
    order_id: Optional[UUID]
    invoice_number: str
    status: InvoiceStatus
    invoice_date: datetime
    due_date: Optional[datetime]
    currency: str
    exchange_rate: Optional[Decimal]
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    total: Decimal
    paid_amount: Decimal
    balance_due: Decimal
    notes: Optional[str]
    created_by: Optional[UUID]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    customer_name: Optional[str] = None
    order_number: Optional[str] = None
    items: list[InvoiceItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    is_overdue: Optional[bool] = None

    model_config = {"from_attributes": True}


class InvoiceDetailResponse(InvoiceResponse):
    """Detailed invoice response with payments."""

    payments: list["PaymentResponse"] = Field(default_factory=list)


# Add after InvoiceCreateRequest

class InvoiceUpdateRequest(BaseModel):
    """Invoice update request schema."""

    due_date: Optional[datetime] = Field(None, description="Due date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    status: Optional[InvoiceStatus] = Field(None, description="Invoice status")

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_due_date = field_validator("due_date")(_optional_tz_aware)


# ============================================================================
# Fulfillment Schemas
# ============================================================================

class FulfillmentItemCreateRequest(BaseModel):
    """Fulfillment item creation request schema."""

    order_item_id: UUID = Field(..., description="Order item ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity shipped")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD


class OrderFulfillmentCreateRequest(BaseModel):
    """Order fulfillment creation request schema."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[FulfillmentItemCreateRequest] = Field(..., min_length=1, description="Fulfillment items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)


class FulfillmentItemResponse(BaseModel):
    """Fulfillment item response schema."""

    id: UUID
    fulfillment_id: UUID
    order_item_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class OrderFulfillmentResponse(BaseModel):
    """Order fulfillment response schema."""

    id: UUID
    organization_id: UUID
    order_id: UUID
    warehouse_id: UUID
    fulfillment_number: str
    status: FulfillmentStatus
    shipping_method: Optional[str]
    tracking_number: Optional[str]
    shipping_cost: Optional[Decimal]
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]
    notes: Optional[str]
    created_by: Optional[UUID]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    items: list[FulfillmentItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None

    model_config = {"from_attributes": True}


class FulfillmentShipRequest(BaseModel):
    """Fulfillment shipment request schema."""

    tracking_number: Optional[str] = Field(None, max_length=100, description="Tracking number")
    items: Optional[list[dict[str, Any]]] = Field(None, description="Item shipments with quantities")

    _normalize_tracking_number = field_validator("tracking_number", mode="before")(_strip_optional)


# ============================================================================
# Payment Schemas (for invoice payments)
# ============================================================================

class PaymentResponse(BaseModel):
    """Payment response schema for invoices."""

    id: UUID
    organization_id: UUID
    subscription_id: Optional[UUID]
    invoice_id: Optional[UUID]
    customer_id: UUID
    payment_number: str
    amount: Decimal
    method: str
    status: str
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


# ============================================================================
# Forward References
# ============================================================================

# Rebuild models with forward references
SalesOrderDetailResponse.model_rebuild()
InvoiceDetailResponse.model_rebuild()
