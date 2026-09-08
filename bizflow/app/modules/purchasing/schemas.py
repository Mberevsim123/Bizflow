"""Purchasing module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.common.enums import (
    RequisitionStatus,
    PurchaseOrderStatus,
    ReceiptStatus,
    ReturnStatus,
    PurchaseOrderType,
)

_MONEY_KWARGS = {"max_digits": 19, "decimal_places": 4}
_PRIORITIES = {"low", "medium", "high", "urgent"}
_DISCOUNT_TYPES = {"percentage", "fixed"}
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


def _normalize_priority(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    priority = _strip_required(value).lower()
    if priority not in _PRIORITIES:
        raise ValueError("Priority must be one of: high, low, medium, urgent")
    return priority


def _normalize_discount_type(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    discount_type = _strip_required(value).lower()
    if discount_type not in _DISCOUNT_TYPES:
        raise ValueError("Discount type must be one of: fixed, percentage")
    return discount_type


def _normalize_currency(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    currency = _strip_required(value).upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ValueError("Currency must be a 3-letter ISO code")
    return currency


def _require_tz_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value


def _optional_tz_aware(value: datetime | None) -> datetime | None:
    return _require_tz_aware(value) if value is not None else None


# ===== Purchase Requisition Schemas =====

class PurchaseRequisitionItemCreateRequest(BaseModel):
    """Purchase requisition item creation request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity requested")
    unit_price: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Estimated unit price")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)


class PurchaseRequisitionCreateRequest(BaseModel):
    """Purchase requisition creation request."""

    title: str = Field(..., min_length=1, max_length=255, description="Requisition title")
    description: Optional[str] = Field(None, max_length=1000, description="Requisition description")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    priority: str = Field("medium", description="Priority level (low, medium, high, urgent)")
    required_date: Optional[datetime] = Field(None, description="Date when items are needed")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    items: list[PurchaseRequisitionItemCreateRequest] = Field(..., min_length=1, description="Requisition items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_title = field_validator("title", mode="before")(_strip_required)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)
    _normalize_department = field_validator("department", mode="before")(_strip_optional)
    _normalize_priority = field_validator("priority", mode="before")(_normalize_priority)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_required_date = field_validator("required_date")(_optional_tz_aware)


class PurchaseRequisitionUpdateRequest(BaseModel):
    """Purchase requisition update request."""

    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Requisition title")
    description: Optional[str] = Field(None, max_length=1000, description="Requisition description")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    priority: Optional[str] = Field(None, description="Priority level")
    required_date: Optional[datetime] = Field(None, description="Date when items are needed")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_title = field_validator("title", mode="before")(_strip_optional)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)
    _normalize_department = field_validator("department", mode="before")(_strip_optional)
    _normalize_priority = field_validator("priority", mode="before")(_normalize_priority)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_required_date = field_validator("required_date")(_optional_tz_aware)


class PurchaseRequisitionItemResponse(BaseModel):
    """Purchase requisition item response schema."""

    id: UUID
    requisition_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    unit_price: Optional[Decimal]
    total: Optional[Decimal]
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class PurchaseRequisitionResponse(BaseModel):
    """Purchase requisition response schema."""

    id: UUID
    organization_id: UUID
    requisition_number: str
    status: RequisitionStatus
    title: str
    description: Optional[str]
    department: Optional[str]
    requested_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    converted_order_id: Optional[UUID]
    priority: str
    required_date: Optional[datetime]
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    items: list[PurchaseRequisitionItemResponse] = Field(default_factory=list)
    requested_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None

    model_config = {"from_attributes": True}


class PurchaseRequisitionApproveRequest(BaseModel):
    """Purchase requisition approval request.

    The authenticated actor is used as approved_by; clients cannot approve as another user.
    """

    model_config = {"extra": "forbid"}


# ===== Purchase Order Schemas =====

class PurchaseOrderItemCreateRequest(BaseModel):
    """Purchase order item creation request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: Decimal = Field(..., ge=0, **_MONEY_KWARGS, description="Unit price")
    discount_type: Optional[str] = Field(None, description="Discount type (percentage, fixed)")
    discount_value: Optional[Decimal] = Field(None, ge=0, **_MONEY_KWARGS, description="Discount value")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_discount_type = field_validator("discount_type", mode="before")(_normalize_discount_type)

    @model_validator(mode="after")
    def validate_discount_amount(self) -> "PurchaseOrderItemCreateRequest":
        if self.discount_type == "percentage" and self.discount_value is not None and self.discount_value > 100:
            raise ValueError("Percentage discount cannot exceed 100")
        return self


class PurchaseOrderCreateRequest(BaseModel):
    """Purchase order creation request."""

    supplier_id: UUID = Field(..., description="Supplier ID")
    order_type: PurchaseOrderType = Field(PurchaseOrderType.STANDARD, description="Order type")
    expected_delivery_date: Optional[datetime] = Field(None, description="Expected delivery date")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    payment_terms: Optional[str] = Field(None, max_length=100, description="Payment terms")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[PurchaseOrderItemCreateRequest] = Field(..., min_length=1, description="Order items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_currency = field_validator("currency", mode="before")(_normalize_currency)
    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)
    _normalize_payment_terms = field_validator("payment_terms", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_expected_delivery_date = field_validator("expected_delivery_date")(_optional_tz_aware)


class PurchaseOrderUpdateRequest(BaseModel):
    """Purchase order update request."""

    expected_delivery_date: Optional[datetime] = Field(None, description="Expected delivery date")
    shipping_address: Optional[dict[str, Any]] = Field(None, description="Shipping address")
    billing_address: Optional[dict[str, Any]] = Field(None, description="Billing address")
    shipping_method: Optional[str] = Field(None, max_length=100, description="Shipping method")
    payment_terms: Optional[str] = Field(None, max_length=100, description="Payment terms")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_shipping_method = field_validator("shipping_method", mode="before")(_strip_optional)
    _normalize_payment_terms = field_validator("payment_terms", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_expected_delivery_date = field_validator("expected_delivery_date")(_optional_tz_aware)


class PurchaseOrderItemResponse(BaseModel):
    """Purchase order item response schema."""

    id: UUID
    order_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    quantity_received: int
    quantity_returned: int
    unit_price: Decimal
    discount_type: Optional[str]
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
    remaining_to_receive: Optional[int] = None

    model_config = {"from_attributes": True}


class PurchaseOrderResponse(BaseModel):
    """Purchase order response schema."""

    id: UUID
    organization_id: UUID
    supplier_id: UUID
    order_number: str
    status: PurchaseOrderStatus
    order_type: PurchaseOrderType
    order_date: datetime
    expected_delivery_date: Optional[datetime]
    currency: str
    exchange_rate: Optional[Decimal]
    subtotal: Decimal
    tax_total: Decimal
    discount_total: Decimal
    total: Decimal
    shipping_address: Optional[dict[str, Any]]
    billing_address: Optional[dict[str, Any]]
    shipping_method: Optional[str]
    payment_terms: Optional[str]
    notes: Optional[str]
    created_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    received_by: Optional[UUID]
    received_at: Optional[datetime]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    supplier_name: Optional[str] = None
    items: list[PurchaseOrderItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None
    received_by_name: Optional[str] = None
    is_fully_received: Optional[bool] = None

    model_config = {"from_attributes": True}


class PurchaseOrderDetailResponse(PurchaseOrderResponse):
    """Detailed purchase order response with relationships."""

    receipts: list["GoodsReceiptResponse"] = Field(default_factory=list)
    returns: list["PurchaseReturnResponse"] = Field(default_factory=list)


class PurchaseOrderApproveRequest(BaseModel):
    """Purchase order approval request.

    The authenticated actor is used as approved_by; clients cannot approve as another user.
    """

    model_config = {"extra": "forbid"}


# ===== Goods Receipt Schemas =====

class GoodsReceiptItemCreateRequest(BaseModel):
    """Goods receipt item creation request."""

    order_item_id: UUID = Field(..., description="Order item ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity received")
    unit_price: Decimal = Field(..., ge=0, **_MONEY_KWARGS, description="Unit price")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)


class GoodsReceiptCreateRequest(BaseModel):
    """Goods receipt creation request."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    receipt_date: Optional[datetime] = Field(None, description="Receipt date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[GoodsReceiptItemCreateRequest] = Field(..., min_length=1, description="Receipt items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_receipt_date = field_validator("receipt_date")(_optional_tz_aware)


class GoodsReceiptItemResponse(BaseModel):
    """Goods receipt item response schema."""

    id: UUID
    receipt_id: UUID
    order_item_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    unit_price: Decimal
    total: Decimal
    notes: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class GoodsReceiptResponse(BaseModel):
    """Goods receipt response schema."""

    id: UUID
    organization_id: UUID
    order_id: UUID
    warehouse_id: UUID
    receipt_number: str
    status: ReceiptStatus
    receipt_date: datetime
    notes: Optional[str]
    received_by: Optional[UUID]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    items: list[GoodsReceiptItemResponse] = Field(default_factory=list)
    received_by_name: Optional[str] = None

    model_config = {"from_attributes": True}


class GoodsReceiptConfirmRequest(BaseModel):
    """Goods receipt confirmation request.

    The authenticated actor is used as received_by; clients cannot receive as another user.
    """

    model_config = {"extra": "forbid"}


# ===== Purchase Return Schemas =====

class PurchaseReturnItemCreateRequest(BaseModel):
    """Purchase return item creation request."""

    order_item_id: UUID = Field(..., description="Order item ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity returned")
    unit_price: Decimal = Field(..., ge=0, **_MONEY_KWARGS, description="Unit price")
    reason: Optional[str] = Field(None, max_length=500, description="Return reason")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_reason = field_validator("reason", mode="before")(_strip_optional)


class PurchaseReturnCreateRequest(BaseModel):
    """Purchase return creation request."""

    reason: str = Field(..., min_length=1, max_length=255, description="Return reason")
    return_date: Optional[datetime] = Field(None, description="Return date")
    notes: Optional[str] = Field(None, max_length=1000, description="Additional notes")
    items: list[PurchaseReturnItemCreateRequest] = Field(..., min_length=1, description="Return items")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    _normalize_reason = field_validator("reason", mode="before")(_strip_required)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)
    _validate_return_date = field_validator("return_date")(_optional_tz_aware)


class PurchaseReturnItemResponse(BaseModel):
    """Purchase return item response schema."""

    id: UUID
    return_id: UUID
    order_item_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    unit_price: Decimal
    total: Decimal
    reason: Optional[str]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True}


class PurchaseReturnResponse(BaseModel):
    """Purchase return response schema."""

    id: UUID
    organization_id: UUID
    order_id: UUID
    supplier_id: UUID
    return_number: str
    status: ReturnStatus
    return_date: datetime
    reason: str
    notes: Optional[str]
    created_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    credited_at: Optional[datetime]
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    # Nested fields
    supplier_name: Optional[str] = None
    items: list[PurchaseReturnItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None

    model_config = {"from_attributes": True}


class PurchaseReturnApproveRequest(BaseModel):
    """Purchase return approval request.

    The authenticated actor is used as approved_by; clients cannot approve as another user.
    """

    model_config = {"extra": "forbid"}


# ===== Summary Schemas =====

class PurchasingSummaryResponse(BaseModel):
    """Purchasing summary response."""

    total_requisitions: int
    total_orders: int
    total_purchase_value: Decimal
    pending_approvals: int
    overdue_orders: int
    by_status: list[dict[str, Any]]


# Forward references for nested schemas
PurchaseOrderDetailResponse.model_rebuild()
