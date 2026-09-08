"""Inventory module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.common.enums import (
    InventoryMovementType,
    InventoryMovementStatus,
    StockReservationStatus,
    StockTransferStatus,
    InventoryCountStatus,
)


# ===== Stock Balance Schemas =====

class StockBalanceResponse(BaseModel):
    """Stock balance response schema."""

    id: UUID
    organization_id: UUID
    warehouse_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity_on_hand: int
    quantity_reserved: int
    quantity_available: int
    quantity_ordered: int
    reorder_point: Optional[int]
    max_stock_level: Optional[int]
    safety_stock: Optional[int]
    last_movement_at: Optional[datetime]
    last_counted_at: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    variant_attributes: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class StockBalanceListResponse(BaseModel):
    """Stock balance list response with totals."""

    items: list[StockBalanceResponse]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def create(
        cls,
        items: list[StockBalanceResponse],
        total: int,
        page: int,
        page_size: int,
    ) -> StockBalanceListResponse:
        """Create a paginated response."""
        pages = (total + page_size - 1) // page_size if total > 0 else 1
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )


# ===== Inventory Movement Schemas =====

class InventoryMovementItemCreateRequest(BaseModel):
    """Inventory movement item creation request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., gt=0, description="Quantity moved")
    unit_cost: Optional[Decimal] = Field(None, ge=0, description="Unit cost")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class InventoryMovementCreateRequest(BaseModel):
    """Inventory movement creation request."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    movement_type: InventoryMovementType = Field(..., description="Movement type")
    reference_type: Optional[str] = Field(None, max_length=50, description="Reference type")
    reference_id: Optional[UUID] = Field(None, description="Reference document ID")
    description: Optional[str] = Field(None, max_length=1000, description="Description")
    movement_date: Optional[datetime] = Field(None, description="Movement date")
    items: list[InventoryMovementItemCreateRequest] = Field(..., min_length=1, description="Movement items")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_items(self) -> InventoryMovementCreateRequest:
        """Validate that items have valid quantities."""
        if not self.items:
            raise ValueError("At least one item is required")
        return self


class InventoryMovementItemResponse(BaseModel):
    """Inventory movement item response schema."""

    id: UUID
    movement_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity: int
    quantity_before: int
    quantity_after: int
    unit_cost: Optional[Decimal]
    total_cost: Optional[Decimal]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class InventoryMovementResponse(BaseModel):
    """Inventory movement response schema."""

    id: UUID
    organization_id: UUID
    warehouse_id: UUID
    movement_type: InventoryMovementType
    reference_type: Optional[str]
    reference_id: Optional[UUID]
    status: InventoryMovementStatus
    description: Optional[str]
    movement_date: datetime
    created_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    items: list[InventoryMovementItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class InventoryMovementApproveRequest(BaseModel):
    """Inventory movement approval request."""


class InventoryMovementRejectRequest(BaseModel):
    """Inventory movement rejection request."""

    reason: str = Field(..., min_length=1, max_length=500, description="Rejection reason")

# ===== Stock Reservation Schemas =====

class StockReservationCreateRequest(BaseModel):
    """Stock reservation creation request."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    reference_type: str = Field(..., max_length=50, description="Reference type")
    reference_id: UUID = Field(..., description="Reference document ID")
    reference_item_id: Optional[UUID] = Field(None, description="Reference item ID")
    quantity: int = Field(..., gt=0, description="Quantity to reserve")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class StockReservationResponse(BaseModel):
    """Stock reservation response schema."""

    id: UUID
    organization_id: UUID
    warehouse_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    reference_type: str
    reference_id: UUID
    reference_item_id: Optional[UUID]
    quantity: int
    quantity_fulfilled: int
    status: StockReservationStatus
    expires_at: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    remaining_quantity: Optional[int] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class StockReservationFulfillRequest(BaseModel):
    """Stock reservation fulfillment request."""

    quantity: int = Field(..., gt=0, description="Quantity to fulfill")


# ===== Stock Transfer Schemas =====

class StockTransferItemCreateRequest(BaseModel):
    """Stock transfer item creation request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity_requested: int = Field(..., gt=0, description="Quantity requested")
    unit_cost: Optional[Decimal] = Field(None, ge=0, description="Unit cost")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class StockTransferCreateRequest(BaseModel):
    """Stock transfer creation request."""

    source_warehouse_id: UUID = Field(..., description="Source warehouse ID")
    destination_warehouse_id: UUID = Field(..., description="Destination warehouse ID")
    description: Optional[str] = Field(None, max_length=1000, description="Description")
    expected_delivery_date: Optional[datetime] = Field(None, description="Expected delivery date")
    items: list[StockTransferItemCreateRequest] = Field(..., min_length=1, description="Transfer items")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_warehouses(self) -> StockTransferCreateRequest:
        """Validate that source and destination warehouses are different."""
        if self.source_warehouse_id == self.destination_warehouse_id:
            raise ValueError("Source and destination warehouses must be different")
        return self

    @model_validator(mode="after")
    def validate_items(self) -> StockTransferCreateRequest:
        """Validate that items have valid quantities."""
        if not self.items:
            raise ValueError("At least one item is required")
        return self


class StockTransferItemResponse(BaseModel):
    """Stock transfer item response schema."""

    id: UUID
    transfer_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    quantity_requested: int
    quantity_shipped: int
    quantity_received: int
    unit_cost: Optional[Decimal]
    total_cost: Optional[Decimal]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    remaining_to_ship: Optional[int] = None
    remaining_to_receive: Optional[int] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class StockTransferResponse(BaseModel):
    """Stock transfer response schema."""

    id: UUID
    organization_id: UUID
    source_warehouse_id: UUID
    destination_warehouse_id: UUID
    transfer_number: str
    status: StockTransferStatus
    description: Optional[str]
    requested_by: Optional[UUID]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    shipped_at: Optional[datetime]
    received_at: Optional[datetime]
    expected_delivery_date: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    source_warehouse_name: Optional[str] = None
    destination_warehouse_name: Optional[str] = None
    items: list[StockTransferItemResponse] = Field(default_factory=list)
    requested_by_name: Optional[str] = None
    approved_by_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class StockTransferApproveRequest(BaseModel):
    """Stock transfer approval request."""


class StockTransferShipRequest(BaseModel):
    """Stock transfer shipment request."""

    items: Optional[list[dict[str, Any]]] = Field(
        None,
        description="Item shipments with quantities (if partial)",
    )


class StockTransferReceiveRequest(BaseModel):
    """Stock transfer receipt request."""

    items: Optional[list[dict[str, Any]]] = Field(
        None,
        description="Item receipts with quantities (if partial)",
    )


# ===== Inventory Count Schemas =====

class InventoryCountItemCreateRequest(BaseModel):
    """Inventory count item creation request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    system_quantity: int = Field(0, ge=0, description="System quantity")
    notes: Optional[str] = Field(None, max_length=500, description="Notes")


class InventoryCountCreateRequest(BaseModel):
    """Inventory count creation request."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    count_type: str = Field("full", description="Count type (full, partial, cycle)")
    description: Optional[str] = Field(None, max_length=1000, description="Description")
    scheduled_date: Optional[datetime] = Field(None, description="Scheduled date")
    items: list[InventoryCountItemCreateRequest] = Field(..., min_length=1, description="Count items")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_items(self) -> InventoryCountCreateRequest:
        """Validate that items have valid quantities."""
        if not self.items:
            raise ValueError("At least one item is required")
        return self


class InventoryCountItemResponse(BaseModel):
    """Inventory count item response schema."""

    id: UUID
    count_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    system_quantity: int
    counted_quantity: Optional[int]
    difference: Optional[int]
    adjustment_quantity: Optional[int]
    notes: Optional[str]
    counted_by: Optional[UUID]
    counted_at: Optional[datetime]
    verified_by: Optional[UUID]
    verified_at: Optional[datetime]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    counted_by_name: Optional[str] = None
    verified_by_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class InventoryCountResponse(BaseModel):
    """Inventory count response schema."""

    id: UUID
    organization_id: UUID
    warehouse_id: UUID
    count_number: str
    status: InventoryCountStatus
    count_type: str
    description: Optional[str]
    scheduled_date: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_by: Optional[UUID]
    completed_by: Optional[UUID]
    adjustments_made: bool
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    items: list[InventoryCountItemResponse] = Field(default_factory=list)
    created_by_name: Optional[str] = None
    completed_by_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class InventoryCountStartRequest(BaseModel):
    """Inventory count start request."""


class InventoryCountItemRecordRequest(BaseModel):
    """Inventory count item recording request."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    counted_quantity: int = Field(..., ge=0, description="Physical counted quantity")
    notes: Optional[str] = Field(None, max_length=500, description="Notes")


class InventoryCountCompleteRequest(BaseModel):
    """Inventory count completion request."""

    apply_adjustments: bool = Field(True, description="Apply inventory adjustments")
    items: list[InventoryCountItemRecordRequest] = Field(..., description="Counted items")


# ===== Stock Adjustment Schemas =====

class StockAdjustmentRequest(BaseModel):
    """Stock adjustment request."""

    warehouse_id: UUID = Field(..., description="Warehouse ID")
    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    quantity: int = Field(..., description="Adjustment quantity (positive for increase)")
    reason: str = Field(..., min_length=1, max_length=500, description="Adjustment reason")
    reference_type: Optional[str] = Field(None, max_length=50, description="Reference type")
    reference_id: Optional[UUID] = Field(None, description="Reference document ID")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


# ===== Low Stock Alert Schemas =====

class LowStockAlertResponse(BaseModel):
    """Low stock alert response schema."""

    id: UUID
    organization_id: UUID
    warehouse_id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    current_quantity: int
    threshold_quantity: int
    alert_type: str
    message: Optional[str]
    is_resolved: bool
    resolved_at: Optional[datetime]
    resolved_by: Optional[UUID]
    metadata: Optional[dict[str, Any]] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata",
    )
    created_at: datetime
    updated_at: datetime

    # Nested fields
    warehouse_name: Optional[str] = None
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_name: Optional[str] = None
    resolved_by_name: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class LowStockAlertResolveRequest(BaseModel):
    """Low stock alert resolution request."""


# ===== Inventory Summary Schemas =====

class InventorySummaryResponse(BaseModel):
    """Inventory summary response."""

    total_products: int
    total_warehouses: int
    total_stock_value: Decimal
    total_quantity_on_hand: int
    total_quantity_reserved: int
    total_quantity_available: int
    total_quantity_ordered: int
    low_stock_count: int
    out_of_stock_count: int
    overstock_count: int
    last_updated: datetime


class WarehouseInventorySummary(BaseModel):
    """Warehouse inventory summary."""

    warehouse_id: UUID
    warehouse_name: str
    total_products: int
    total_quantity_on_hand: int
    total_quantity_available: int
    total_stock_value: Decimal
    low_stock_count: int
    out_of_stock_count: int


class ProductInventorySummary(BaseModel):
    """Product inventory summary across warehouses."""

    product_id: UUID
    product_name: str
    product_sku: str
    variant_id: Optional[UUID]
    variant_name: Optional[str]
    total_quantity_on_hand: int
    total_quantity_reserved: int
    total_quantity_available: int
    total_quantity_ordered: int
    warehouses: list[dict[str, Any]]
    is_low_stock: bool
    is_out_of_stock: bool
    is_overstocked: bool
