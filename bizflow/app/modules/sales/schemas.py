"""Sales module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.common.enums import SalesOrderStatus, InvoiceStatus
from app.common.enums import (
    SalesQuotationStatus,
    FulfillmentStatus,
    DiscountType,
    TaxCalculationType,
)


# ============================================================================
# Sales Quotation Schemas
# ============================================================================

class SalesQuotationItemCreateRequest(BaseModel):
    """Sales quotation item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class SalesQuotationCreateRequest(BaseModel):
    """Sales quotation creation request schema."""

    customer_id: UUID = Field(..., description="Customer ID")
    valid_until: Optional[datetime] = Field(None, description="Expiration date")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    terms: Optional[str] = Field(None, max_length=1000, description="Terms and conditions")
    items: list[SalesQuotationItemCreateRequest] = Field(..., min_length=1, description="Quotation items")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        """Validate currency code."""
        return value.upper()


class SalesQuotationUpdateRequest(BaseModel):
    """Sales quotation update request schema."""

    valid_until: Optional[datetime] = Field(None, description="Expiration date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    terms: Optional[str] = Field(None, max_length=1000, description="Terms and conditions")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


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
    metadata: Optional[dict[str, Any]]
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
    metadata: Optional[dict[str, Any]]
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


# ============================================================================
# Sales Order Schemas
# ============================================================================

class SalesOrderItemCreateRequest(BaseModel):
    """Sales order item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: Decimal = Field(..., gt=0, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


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
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        """Validate currency code."""
        return value.upper()


class SalesOrderUpdateRequest(BaseModel):
    """Sales order update request schema."""

    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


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
    metadata: Optional[dict[str, Any]]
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
    metadata: Optional[dict[str, Any]]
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


# ============================================================================
# Invoice Schemas
# ============================================================================

class InvoiceItemCreateRequest(BaseModel):
    """Invoice item creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity")
    unit_price: Decimal = Field(..., gt=0, description="Unit price")
    discount_type: Optional[DiscountType] = Field(None, description="Discount type")
    discount_value: Optional[Decimal] = Field(None, ge=0, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class InvoiceCreateRequest(BaseModel):
    """Invoice creation request schema."""

    order_id: UUID = Field(..., description="Order ID to invoice")
    due_date: Optional[datetime] = Field(None, description="Due date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")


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
    metadata: Optional[dict[str, Any]]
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
    metadata: Optional[dict[str, Any]]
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


class SalesOrderUpdateRequest(BaseModel):
    """Sales order update request schema."""

    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


# ============================================================================
# Fulfillment Schemas
# ============================================================================

class FulfillmentItemCreateRequest(BaseModel):
    """Fulfillment item creation request schema."""

    order_item_id: UUID = Field(..., description="Order item ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity shipped")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class OrderFulfillmentCreateRequest(BaseModel):
    """Order fulfillment creation request schema."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[FulfillmentItemCreateRequest] = Field(..., min_length=1, description="Fulfillment items")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class FulfillmentItemResponse(BaseModel):
    """Fulfillment item response schema."""

    id: UUID
    fulfillment_id: UUID
    order_item_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    metadata: Optional[dict[str, Any]]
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
    metadata: Optional[dict[str, Any]]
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
    metadata: Optional[dict[str, Any]]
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