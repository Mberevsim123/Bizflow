"""Inventory module SQLAlchemy ORM models.

Defines the database schema for inventory management including stock balances,
movements, reservations, transfers, and counts.
"""
from __future__ import annotations

from datetime import datetime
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
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import (
    InventoryMovementType,
    InventoryMovementStatus,
    StockReservationStatus,
    StockTransferStatus,
    InventoryCountStatus,
)
from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.organization.models import Organization, Warehouse
    from app.modules.catalog.models import Product, ProductVariant
    from app.modules.identity.models import User


def _related_name(entity: Any | None) -> str | None:
    """Return a display name from a loaded relationship."""
    if entity is None:
        return None
    return getattr(entity, "name", None) or getattr(entity, "full_name", None)


def _related_sku(entity: Any | None) -> str | None:
    """Return SKU from a loaded product relationship."""
    if entity is None:
        return None
    return getattr(entity, "sku", None)


def _user_name(entity: Any | None) -> str | None:
    """Return a display name from a loaded user relationship."""
    if entity is None:
        return None
    return getattr(entity, "full_name", None) or getattr(entity, "email", None)


class StockBalance(Base):
    """Current stock balance for a product/variant at a warehouse.

    This represents the single source of truth for current inventory levels.
    All stock changes are recorded through InventoryMovement.
    """

    __tablename__ = "stock_balances"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique balance identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    quantity_on_hand: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Current physical stock quantity",
    )
    quantity_reserved: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity reserved for orders",
    )
    quantity_available: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Available quantity (on_hand - reserved)",
    )
    quantity_ordered: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity on order (incoming purchase orders)",
    )
    reorder_point: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Stock level triggering reorder",
    )
    max_stock_level: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Maximum desired stock level",
    )
    safety_stock: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Safety stock level",
    )
    last_movement_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Timestamp of last inventory movement",
    )
    last_counted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Timestamp of last physical count",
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
    warehouse: Mapped["Warehouse"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )

    @property
    def warehouse_name(self) -> str | None:
        return _related_name(self.warehouse)

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    @property
    def variant_attributes(self) -> dict[str, Any] | None:
        return getattr(self.variant, "attributes", None) if self.variant else None

    __table_args__ = (
        CheckConstraint("quantity_on_hand >= 0", name="ck_stock_balances_on_hand_non_negative"),
        CheckConstraint("quantity_reserved >= 0", name="ck_stock_balances_reserved_non_negative"),
        CheckConstraint("quantity_ordered >= 0", name="ck_stock_balances_ordered_non_negative"),
        CheckConstraint("quantity_available >= 0", name="ck_stock_balances_available_non_negative"),
        CheckConstraint(
            "quantity_available = quantity_on_hand - quantity_reserved",
            name="ck_stock_balances_available_matches_reserved",
        ),
        Index("ix_stock_balances_organization_id", "organization_id"),
        Index("ix_stock_balances_warehouse_id", "warehouse_id"),
        Index("ix_stock_balances_product_id", "product_id"),
        Index("ix_stock_balances_variant_id", "variant_id"),
        Index("ix_stock_balances_quantity_on_hand", "quantity_on_hand"),
        Index("ix_stock_balances_quantity_available", "quantity_available"),
        Index("ix_stock_balances_quantity_ordered", "quantity_ordered"),
        Index("ix_stock_balances_last_movement_at", "last_movement_at"),
        Index(
            "uix_stock_balances_base_product",
            "warehouse_id",
            "product_id",
            unique=True,
            postgresql_where=text("variant_id IS NULL"),
        ),
        UniqueConstraint(
            "warehouse_id",
            "product_id",
            "variant_id",
            name="uq_stock_balances_warehouse_product_variant",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
        quantity_on_hand: int = 0,
        quantity_reserved: int = 0,
        quantity_ordered: int = 0,
        **kwargs: Any,
    ) -> StockBalance:
        """Create a new stock balance instance."""
        if quantity_on_hand < 0:
            raise ValueError("On-hand quantity cannot be negative")
        if quantity_reserved < 0:
            raise ValueError("Reserved quantity cannot be negative")
        if quantity_ordered < 0:
            raise ValueError("Ordered quantity cannot be negative")
        if quantity_reserved > quantity_on_hand:
            raise ValueError("Reserved quantity cannot exceed on-hand quantity")

        return cls(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id,
            quantity_on_hand=quantity_on_hand,
            quantity_reserved=quantity_reserved,
            quantity_ordered=quantity_ordered,
            quantity_available=quantity_on_hand - quantity_reserved,
            **kwargs,
        )

    def update_quantities(self) -> None:
        """Recalculate available quantity from on_hand and reserved."""
        self.quantity_available = self.quantity_on_hand - self.quantity_reserved

    def add_stock(self, quantity: int) -> None:
        """Add stock to on-hand quantity."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self.quantity_on_hand += quantity
        self.update_quantities()
        self.last_movement_at = utc_now()

    def remove_stock(self, quantity: int) -> None:
        """Remove stock from on-hand quantity."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if quantity > self.quantity_available:
            raise ValueError(f"Insufficient available stock: {self.quantity_available}")
        self.quantity_on_hand -= quantity
        self.update_quantities()
        self.last_movement_at = utc_now()

    def reserve_stock(self, quantity: int) -> None:
        """Reserve stock for an order."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        available = self.quantity_available
        if quantity > available:
            raise ValueError(f"Insufficient available stock: {available}")
        self.quantity_reserved += quantity
        self.update_quantities()

    def release_reservation(self, quantity: int) -> None:
        """Release reserved stock."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if quantity > self.quantity_reserved:
            raise ValueError(f"Insufficient reserved stock: {self.quantity_reserved}")
        self.quantity_reserved -= quantity
        self.update_quantities()

    def is_low_stock(self) -> bool:
        """Check if stock is below reorder point."""
        if self.reorder_point is None:
            return False
        return self.quantity_available <= self.reorder_point

    def is_out_of_stock(self) -> bool:
        """Check if stock is out of stock."""
        return self.quantity_available <= 0

    def is_overstocked(self) -> bool:
        """Check if stock exceeds max stock level."""
        if self.max_stock_level is None:
            return False
        return self.quantity_on_hand > self.max_stock_level

    def __repr__(self) -> str:
        return (
            f"<StockBalance(warehouse={self.warehouse_id}, "
            f"product={self.product_id}, on_hand={self.quantity_on_hand})>"
        )


class InventoryMovement(Base):
    """Inventory movement record for tracking all stock changes.

    This is an append-only log of all inventory changes for audit purposes.
    """

    __tablename__ = "inventory_movements"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique movement identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    movement_type: Mapped[InventoryMovementType] = mapped_column(
        String(50),
        nullable=False,
        doc="Type of movement (inbound, outbound, adjustment, etc.)",
    )
    reference_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        doc="Type of reference document (purchase_order, sales_order, etc.)",
    )
    reference_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
        doc=(
            "Reference document ID. Polymorphic pointer keyed together "
            "with reference_type - no single target table, so no "
            "ForeignKey; column type is resolved via the ORM's UUID "
            "type_annotation_map from the Mapped[UUID] annotation."
        ),
    )
    status: Mapped[InventoryMovementStatus] = mapped_column(
        String(50),
        default=InventoryMovementStatus.PENDING,
        nullable=False,
        doc="Movement status",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Movement description",
    )
    movement_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Date of movement",
    )
    created_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created this movement",
    )
    approved_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved this movement",
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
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
    warehouse: Mapped["Warehouse"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    approved_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[approved_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["InventoryMovementItem"]] = relationship(
        back_populates="movement",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def warehouse_name(self) -> str | None:
        return _related_name(self.warehouse)

    @property
    def created_by_name(self) -> str | None:
        return _user_name(self.created_by_user)

    @property
    def approved_by_name(self) -> str | None:
        return _user_name(self.approved_by_user)

    __table_args__ = (
        Index("ix_inventory_movements_organization_id", "organization_id"),
        Index("ix_inventory_movements_warehouse_id", "warehouse_id"),
        Index("ix_inventory_movements_movement_type", "movement_type"),
        Index("ix_inventory_movements_reference_type", "reference_type"),
        Index("ix_inventory_movements_reference_id", "reference_id"),
        Index("ix_inventory_movements_status", "status"),
        Index("ix_inventory_movements_movement_date", "movement_date"),
        Index("ix_inventory_movements_created_by", "created_by"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        warehouse_id: UUID,
        movement_type: InventoryMovementType,
        created_by: UUID | None = None,
        **kwargs: Any,
    ) -> InventoryMovement:
        """Create a new inventory movement instance."""
        return cls(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            movement_type=movement_type,
            created_by=created_by,
            status=InventoryMovementStatus.PENDING,
            **kwargs,
        )

    def approve(self, approved_by: UUID) -> None:
        """Approve the inventory movement."""
        self.status = InventoryMovementStatus.APPROVED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def reject(self, reason: str | None = None) -> None:
        """Reject the inventory movement."""
        self.status = InventoryMovementStatus.REJECTED
        if reason:
            self.description = f"{self.description or ''} (Rejected: {reason})"

    def complete(self) -> None:
        """Mark the movement as completed."""
        self.status = InventoryMovementStatus.COMPLETED

    def cancel(self) -> None:
        """Cancel the inventory movement."""
        self.status = InventoryMovementStatus.CANCELLED

    def __repr__(self) -> str:
        return f"<InventoryMovement(id={self.id}, type={self.movement_type}, status={self.status})>"


class InventoryMovementItem(Base):
    """Individual item within an inventory movement."""

    __tablename__ = "inventory_movement_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    movement_id: Mapped[UUID] = mapped_column(
        ForeignKey("inventory_movements.id", ondelete="CASCADE"),
        nullable=False,
        doc="Movement ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Quantity moved",
    )
    quantity_before: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity before movement",
    )
    quantity_after: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity after movement",
    )
    cost_price: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Cost price at time of movement",
    )
    unit_cost: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Unit cost at time of movement",
    )
    total_cost: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Total cost (quantity * unit_cost)",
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
    movement: Mapped["InventoryMovement"] = relationship(
        back_populates="items",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    __table_args__ = (
        Index("ix_inventory_movement_items_movement_id", "movement_id"),
        Index("ix_inventory_movement_items_product_id", "product_id"),
        Index("ix_inventory_movement_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        movement_id: UUID,
        product_id: UUID,
        quantity: int,
        quantity_before: int = 0,
        quantity_after: int = 0,
        **kwargs: Any,
    ) -> InventoryMovementItem:
        """Create a new inventory movement item instance."""
        return cls(
            movement_id=movement_id,
            product_id=product_id,
            quantity=quantity,
            quantity_before=quantity_before,
            quantity_after=quantity_after,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate total cost from unit cost and quantity."""
        if self.unit_cost is not None and self.quantity is not None:
            self.total_cost = self.unit_cost * self.quantity

    def __repr__(self) -> str:
        return f"<InventoryMovementItem(product={self.product_id}, quantity={self.quantity})>"


class StockReservation(Base):
    """Stock reservation for sales orders or other commitments.

    Reservations ensure stock is allocated for specific orders.
    """

    __tablename__ = "stock_reservations"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique reservation identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    reference_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Type of reference (sales_order, transfer, etc.)",
    )
    reference_id: Mapped[UUID] = mapped_column(
        nullable=False,
        doc=(
            "Reference document ID. Polymorphic pointer keyed together "
            "with reference_type - no single target table, so no "
            "ForeignKey; column type is resolved via the ORM's UUID "
            "type_annotation_map from the Mapped[UUID] annotation."
        ),
    )
    reference_item_id: Mapped[UUID | None] = mapped_column(
        nullable=True,
        doc=(
            "Reference item ID (e.g. a specific sales-order line item). "
            "Same polymorphic-pointer rationale as reference_id above - "
            "no ForeignKey, column type resolved via type_annotation_map."
        ),
    )
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Quantity reserved",
    )
    quantity_fulfilled: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity already fulfilled",
    )
    status: Mapped[StockReservationStatus] = mapped_column(
        String(50),
        default=StockReservationStatus.PENDING,
        nullable=False,
        doc="Reservation status",
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Reservation expiration timestamp",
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
    warehouse: Mapped["Warehouse"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )

    @property
    def warehouse_name(self) -> str | None:
        return _related_name(self.warehouse)

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    @property
    def remaining_quantity(self) -> int:
        return self.quantity - self.quantity_fulfilled

    __table_args__ = (
        Index("ix_stock_reservations_organization_id", "organization_id"),
        Index("ix_stock_reservations_warehouse_id", "warehouse_id"),
        Index("ix_stock_reservations_product_id", "product_id"),
        Index("ix_stock_reservations_variant_id", "variant_id"),
        Index("ix_stock_reservations_reference_type", "reference_type"),
        Index("ix_stock_reservations_reference_id", "reference_id"),
        Index("ix_stock_reservations_reference_item_id", "reference_item_id"),
        Index("ix_stock_reservations_status", "status"),
        Index("ix_stock_reservations_expires_at", "expires_at"),
        UniqueConstraint(
            "reference_type",
            "reference_id",
            "reference_item_id",
            "product_id",
            "variant_id",
            name="uq_reservations_reference_product",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        reference_type: str,
        reference_id: UUID,
        quantity: int,
        **kwargs: Any,
    ) -> StockReservation:
        """Create a new stock reservation instance."""
        quantity_fulfilled = kwargs.pop("quantity_fulfilled", 0)
        status = kwargs.pop("status", StockReservationStatus.PENDING)
        return cls(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            reference_type=reference_type,
            reference_id=reference_id,
            quantity=quantity,
            quantity_fulfilled=quantity_fulfilled,
            status=status,
            **kwargs,
        )

    def fulfill(self, quantity: int) -> None:
        """Fulfill part of the reservation."""
        remaining = self.quantity - self.quantity_fulfilled
        if quantity > remaining:
            raise ValueError(f"Cannot fulfill {quantity}, only {remaining} remaining")
        self.quantity_fulfilled += quantity
        if self.quantity_fulfilled >= self.quantity:
            self.status = StockReservationStatus.FULFILLED
        elif self.quantity_fulfilled > 0:
            self.status = StockReservationStatus.PARTIALLY_FULFILLED

    def cancel(self) -> None:
        """Cancel the reservation."""
        self.status = StockReservationStatus.CANCELLED

    def expire(self) -> None:
        """Mark the reservation as expired."""
        self.status = StockReservationStatus.EXPIRED

    def is_expired(self) -> bool:
        """Check if the reservation has expired."""
        if self.expires_at is None:
            return False
        return utc_now() > self.expires_at

    def __repr__(self) -> str:
        return (
            f"<StockReservation(product={self.product_id}, "
            f"quantity={self.quantity}, status={self.status})>"
        )


class StockTransfer(Base):
    """Stock transfer between warehouses."""

    __tablename__ = "stock_transfers"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique transfer identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    source_warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Source warehouse ID",
    )
    destination_warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Destination warehouse ID",
    )
    transfer_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique transfer number",
    )
    status: Mapped[StockTransferStatus] = mapped_column(
        String(50),
        default=StockTransferStatus.PENDING,
        nullable=False,
        doc="Transfer status",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Transfer description",
    )
    requested_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who requested the transfer",
    )
    approved_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved the transfer",
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
    )
    shipped_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Shipment timestamp",
    )
    received_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Receipt timestamp",
    )
    expected_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Expected delivery date",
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
    source_warehouse: Mapped["Warehouse"] = relationship(
        foreign_keys=[source_warehouse_id],
        lazy="selectin",
        viewonly=True,
    )
    destination_warehouse: Mapped["Warehouse"] = relationship(
        foreign_keys=[destination_warehouse_id],
        lazy="selectin",
        viewonly=True,
    )
    requested_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[requested_by],
        lazy="selectin",
        viewonly=True,
    )
    approved_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[approved_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["StockTransferItem"]] = relationship(
        back_populates="transfer",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def source_warehouse_name(self) -> str | None:
        return _related_name(self.source_warehouse)

    @property
    def destination_warehouse_name(self) -> str | None:
        return _related_name(self.destination_warehouse)

    @property
    def requested_by_name(self) -> str | None:
        return _user_name(self.requested_by_user)

    @property
    def approved_by_name(self) -> str | None:
        return _user_name(self.approved_by_user)

    __table_args__ = (
        Index("ix_stock_transfers_organization_id", "organization_id"),
        Index("ix_stock_transfers_source_warehouse_id", "source_warehouse_id"),
        Index("ix_stock_transfers_destination_warehouse_id", "destination_warehouse_id"),
        Index("ix_stock_transfers_transfer_number", "transfer_number"),
        Index("ix_stock_transfers_status", "status"),
        Index("ix_stock_transfers_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        source_warehouse_id: UUID,
        destination_warehouse_id: UUID,
        transfer_number: str,
        requested_by: UUID | None = None,
        **kwargs: Any,
    ) -> StockTransfer:
        """Create a new stock transfer instance."""
        return cls(
            organization_id=organization_id,
            source_warehouse_id=source_warehouse_id,
            destination_warehouse_id=destination_warehouse_id,
            transfer_number=transfer_number,
            requested_by=requested_by,
            status=StockTransferStatus.PENDING,
            **kwargs,
        )

    def approve(self, approved_by: UUID) -> None:
        """Approve the transfer."""
        self.status = StockTransferStatus.APPROVED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def ship(self) -> None:
        """Mark the transfer as shipped."""
        self.status = StockTransferStatus.SHIPPED
        self.shipped_at = utc_now()

    def receive(self) -> None:
        """Mark the transfer as received."""
        self.status = StockTransferStatus.RECEIVED
        self.received_at = utc_now()

    def complete(self) -> None:
        """Complete the transfer."""
        self.status = StockTransferStatus.COMPLETED

    def cancel(self) -> None:
        """Cancel the transfer."""
        self.status = StockTransferStatus.CANCELLED

    def __repr__(self) -> str:
        return (
            f"<StockTransfer(id={self.id}, number={self.transfer_number}, "
            f"status={self.status})>"
        )


class StockTransferItem(Base):
    """Individual item within a stock transfer."""

    __tablename__ = "stock_transfer_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    transfer_id: Mapped[UUID] = mapped_column(
        ForeignKey("stock_transfers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Transfer ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    quantity_requested: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Quantity requested",
    )
    quantity_shipped: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity actually shipped",
    )
    quantity_received: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity actually received",
    )
    unit_cost: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Unit cost at time of transfer",
    )
    total_cost: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Total cost (quantity * unit_cost)",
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
    transfer: Mapped["StockTransfer"] = relationship(
        back_populates="items",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    @property
    def remaining_to_ship(self) -> int:
        return self.quantity_requested - self.quantity_shipped

    @property
    def remaining_to_receive(self) -> int:
        return self.quantity_shipped - self.quantity_received

    __table_args__ = (
        Index("ix_stock_transfer_items_transfer_id", "transfer_id"),
        Index("ix_stock_transfer_items_product_id", "product_id"),
        Index("ix_stock_transfer_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        transfer_id: UUID,
        product_id: UUID,
        quantity_requested: int,
        **kwargs: Any,
    ) -> StockTransferItem:
        """Create a new stock transfer item instance."""
        return cls(
            transfer_id=transfer_id,
            product_id=product_id,
            quantity_requested=quantity_requested,
            **kwargs,
        )

    def ship(self, quantity: int | None = None) -> None:
        """Mark items as shipped."""
        qty = quantity if quantity is not None else self.quantity_requested
        if qty > self.quantity_requested - self.quantity_shipped:
            raise ValueError("Cannot ship more than requested")
        self.quantity_shipped += qty

    def receive(self, quantity: int | None = None) -> None:
        """Mark items as received."""
        qty = quantity if quantity is not None else self.quantity_shipped
        if qty > self.quantity_shipped - self.quantity_received:
            raise ValueError("Cannot receive more than shipped")
        self.quantity_received += qty

    def calculate_totals(self) -> None:
        """Calculate total cost from unit cost and requested quantity."""
        if self.unit_cost is not None:
            self.total_cost = self.unit_cost * self.quantity_requested

    def remaining_to_ship(self) -> int:
        """Get remaining quantity to ship."""
        return self.quantity_requested - self.quantity_shipped

    def remaining_to_receive(self) -> int:
        """Get remaining quantity to receive."""
        return self.quantity_shipped - self.quantity_received

    def __repr__(self) -> str:
        return (
            f"<StockTransferItem(product={self.product_id}, "
            f"requested={self.quantity_requested}, "
            f"shipped={self.quantity_shipped}, received={self.quantity_received})>"
        )


class InventoryCount(Base):
    """Physical inventory count record."""

    __tablename__ = "inventory_counts"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique count identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    count_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique count number",
    )
    status: Mapped[InventoryCountStatus] = mapped_column(
        String(50),
        default=InventoryCountStatus.PENDING,
        nullable=False,
        doc="Count status",
    )
    count_type: Mapped[str] = mapped_column(
        String(50),
        default="full",
        nullable=False,
        doc="Count type (full, partial, cycle)",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Count description",
    )
    scheduled_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Scheduled date for the count",
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Count start timestamp",
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Count completion timestamp",
    )
    created_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the count",
    )
    completed_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who completed the count",
    )
    adjustments_made: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether adjustments were made based on count",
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
    warehouse: Mapped["Warehouse"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    completed_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[completed_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["InventoryCountItem"]] = relationship(
        back_populates="count",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def warehouse_name(self) -> str | None:
        return _related_name(self.warehouse)

    @property
    def created_by_name(self) -> str | None:
        return _user_name(self.created_by_user)

    @property
    def completed_by_name(self) -> str | None:
        return _user_name(self.completed_by_user)

    __table_args__ = (
        Index("ix_inventory_counts_organization_id", "organization_id"),
        Index("ix_inventory_counts_warehouse_id", "warehouse_id"),
        Index("ix_inventory_counts_count_number", "count_number"),
        Index("ix_inventory_counts_status", "status"),
        Index("ix_inventory_counts_count_type", "count_type"),
        Index("ix_inventory_counts_scheduled_date", "scheduled_date"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        warehouse_id: UUID,
        count_number: str,
        created_by: UUID | None = None,
        **kwargs: Any,
    ) -> InventoryCount:
        """Create a new inventory count instance."""
        return cls(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            count_number=count_number,
            created_by=created_by,
            status=InventoryCountStatus.PENDING,
            **kwargs,
        )

    def start(self) -> None:
        """Start the inventory count."""
        self.status = InventoryCountStatus.IN_PROGRESS
        self.started_at = utc_now()

    def complete(self, completed_by: UUID) -> None:
        """Complete the inventory count."""
        self.status = InventoryCountStatus.COMPLETED
        self.completed_at = utc_now()
        self.completed_by = completed_by

    def cancel(self) -> None:
        """Cancel the inventory count."""
        self.status = InventoryCountStatus.CANCELLED

    def __repr__(self) -> str:
        return (
            f"<InventoryCount(id={self.id}, number={self.count_number}, "
            f"status={self.status})>"
        )


class InventoryCountItem(Base):
    """Individual item within an inventory count."""

    __tablename__ = "inventory_count_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique count item identifier",
    )
    count_id: Mapped[UUID] = mapped_column(
        ForeignKey("inventory_counts.id", ondelete="CASCADE"),
        nullable=False,
        doc="Count ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    system_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="System quantity before count",
    )
    counted_quantity: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc="Physical counted quantity",
    )
    difference: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc="Difference between system and counted",
    )
    adjustment_quantity: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc="Adjustment quantity applied",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Count notes",
    )
    counted_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who performed the count",
    )
    counted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Count timestamp",
    )
    verified_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who verified the count",
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Verification timestamp",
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
    count: Mapped["InventoryCount"] = relationship(
        back_populates="items",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    counted_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[counted_by],
        lazy="selectin",
        viewonly=True,
    )
    verified_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[verified_by],
        lazy="selectin",
        viewonly=True,
    )

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    @property
    def counted_by_name(self) -> str | None:
        return _user_name(self.counted_by_user)

    @property
    def verified_by_name(self) -> str | None:
        return _user_name(self.verified_by_user)

    __table_args__ = (
        Index("ix_inventory_count_items_count_id", "count_id"),
        Index("ix_inventory_count_items_product_id", "product_id"),
        Index("ix_inventory_count_items_variant_id", "variant_id"),
        UniqueConstraint(
            "count_id",
            "product_id",
            "variant_id",
            name="uq_count_items_product_variant",
        ),
    )

    @classmethod
    def create(
        cls,
        count_id: UUID,
        product_id: UUID,
        system_quantity: int = 0,
        **kwargs: Any,
    ) -> InventoryCountItem:
        """Create a new inventory count item instance."""
        return cls(
            count_id=count_id,
            product_id=product_id,
            system_quantity=system_quantity,
            **kwargs,
        )

    def record_count(self, counted_quantity: int, counted_by: UUID) -> None:
        """Record the physical count."""
        self.counted_quantity = counted_quantity
        self.counted_by = counted_by
        self.counted_at = utc_now()
        self.difference = counted_quantity - self.system_quantity

    def verify(self, verified_by: UUID) -> None:
        """Verify the count."""
        self.verified_by = verified_by
        self.verified_at = utc_now()

    def apply_adjustment(self, adjustment_quantity: int) -> None:
        """Apply the adjustment from the count."""
        self.adjustment_quantity = adjustment_quantity

    def __repr__(self) -> str:
        return (
            f"<InventoryCountItem(product={self.product_id}, "
            f"system={self.system_quantity}, counted={self.counted_quantity})>"
        )


class LowStockAlert(Base):
    """Low stock alert for monitoring inventory levels."""

    __tablename__ = "low_stock_alerts"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique alert identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    current_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Current available quantity",
    )
    threshold_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Threshold that triggered the alert",
    )
    alert_type: Mapped[str] = mapped_column(
        String(50),
        default="low_stock",
        nullable=False,
        doc="Alert type (low_stock, out_of_stock, overstock)",
    )
    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Alert message",
    )
    is_resolved: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether the alert has been resolved",
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Resolution timestamp",
    )
    resolved_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who resolved the alert",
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
    warehouse: Mapped["Warehouse"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    product: Mapped["Product"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    resolved_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[resolved_by],
        lazy="selectin",
        viewonly=True,
    )

    @property
    def warehouse_name(self) -> str | None:
        return _related_name(self.warehouse)

    @property
    def product_name(self) -> str | None:
        return _related_name(self.product)

    @property
    def product_sku(self) -> str | None:
        return _related_sku(self.product)

    @property
    def variant_name(self) -> str | None:
        return _related_name(self.variant)

    @property
    def resolved_by_name(self) -> str | None:
        return _user_name(self.resolved_by_user)

    __table_args__ = (
        Index("ix_low_stock_alerts_organization_id", "organization_id"),
        Index("ix_low_stock_alerts_warehouse_id", "warehouse_id"),
        Index("ix_low_stock_alerts_product_id", "product_id"),
        Index("ix_low_stock_alerts_variant_id", "variant_id"),
        Index("ix_low_stock_alerts_alert_type", "alert_type"),
        Index("ix_low_stock_alerts_is_resolved", "is_resolved"),
        Index("ix_low_stock_alerts_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        current_quantity: int,
        threshold_quantity: int,
        alert_type: str = "low_stock",
        **kwargs: Any,
    ) -> LowStockAlert:
        """Create a new low stock alert instance."""
        return cls(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            current_quantity=current_quantity,
            threshold_quantity=threshold_quantity,
            alert_type=alert_type,
            **kwargs,
        )

    def resolve(self, resolved_by: UUID) -> None:
        """Resolve the alert."""
        self.is_resolved = True
        self.resolved_at = utc_now()
        self.resolved_by = resolved_by

    def __repr__(self) -> str:
        return (
            f"<LowStockAlert(product={self.product_id}, "
            f"current={self.current_quantity}, threshold={self.threshold_quantity})>"
        )
