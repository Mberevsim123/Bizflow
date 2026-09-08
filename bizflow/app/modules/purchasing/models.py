"""Purchasing module SQLAlchemy ORM models.

Defines the database schema for purchasing management.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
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
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base
from app.common.enums import (
    RequisitionStatus,
    PurchaseOrderStatus,
    ReceiptStatus,
    ReturnStatus,
    PurchaseOrderType,
)

if TYPE_CHECKING:
    from app.modules.organization.models import Organization, Warehouse
    from app.modules.crm.models import Supplier
    from app.modules.catalog.models import Product, ProductVariant
    from app.modules.identity.models import User


class PurchaseRequisition(Base):
    __tablename__ = "purchase_requisitions"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique requisition identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    requisition_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique requisition number",
    )
    status: Mapped[RequisitionStatus] = mapped_column(
        SQLEnum(RequisitionStatus),
        default=RequisitionStatus.DRAFT,
        nullable=False,
        doc="Requisition status",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Requisition title",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Requisition description",
    )
    department: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Department requesting the purchase",
    )
    requested_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who requested the purchase",
    )
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved the requisition",
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
    )
    converted_order_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="SET NULL"),
        nullable=True,
        doc="Order ID if converted",
    )
    priority: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        nullable=False,
        doc="Priority level (low, medium, high, urgent)",
    )
    required_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Date when items are needed",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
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
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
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
    converted_order: Mapped[Optional["PurchaseOrder"]] = relationship(
        foreign_keys=[converted_order_id],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["PurchaseRequisitionItem"]] = relationship(
        back_populates="requisition",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_purchase_requisitions_organization_id", "organization_id"),
        Index("ix_purchase_requisitions_requisition_number", "requisition_number"),
        UniqueConstraint("organization_id", "requisition_number", name="uq_purchase_requisitions_org_number"),
        Index("ix_purchase_requisitions_status", "status"),
        Index("ix_purchase_requisitions_requested_by", "requested_by"),
        Index("ix_purchase_requisitions_priority", "priority"),
        Index("ix_purchase_requisitions_required_date", "required_date"),
        Index("ix_purchase_requisitions_created_at", "created_at"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="ck_purchase_requisitions_priority"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        requisition_number: str,
        title: str,
        **kwargs: Any,
    ) -> PurchaseRequisition:
        """Create a new purchase requisition instance."""
        return cls(
            organization_id=organization_id,
            requisition_number=requisition_number,
            title=title.strip(),
            **kwargs,
        )

    def approve(self, approved_by: UUID) -> None:
        """Approve the requisition."""
        self.status = RequisitionStatus.APPROVED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def reject(self) -> None:
        """Reject the requisition."""
        self.status = RequisitionStatus.REJECTED

    def convert(self, order_id: UUID) -> None:
        """Mark the requisition as converted."""
        self.status = RequisitionStatus.CONVERTED
        self.converted_order_id = order_id

    def cancel(self) -> None:
        """Cancel the requisition."""
        self.status = RequisitionStatus.CANCELLED

    def __repr__(self) -> str:
        return f"<PurchaseRequisition(id={self.id}, number={self.requisition_number})>"


class PurchaseRequisitionItem(Base):
    """Individual item within a purchase requisition."""

    __tablename__ = "purchase_requisition_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    requisition_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_requisitions.id", ondelete="CASCADE"),
        nullable=False,
        doc="Requisition ID",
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
        default=1,
        nullable=False,
        doc="Quantity requested",
    )
    unit_price: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Estimated unit price",
    )
    total: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Estimated total",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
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
    requisition: Mapped["PurchaseRequisition"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_purchase_requisition_items_requisition_id", "requisition_id"),
        Index("ix_purchase_requisition_items_product_id", "product_id"),
        Index("ix_purchase_requisition_items_variant_id", "variant_id"),
        CheckConstraint("quantity > 0", name="ck_purchase_requisition_items_quantity_positive"),
        CheckConstraint("unit_price IS NULL OR unit_price >= 0", name="ck_purchase_requisition_items_unit_price_non_negative"),
        CheckConstraint("total IS NULL OR total >= 0", name="ck_purchase_requisition_items_total_non_negative"),
    )

    @classmethod
    def create(
        cls,
        requisition_id: UUID,
        product_id: UUID,
        quantity: int,
        **kwargs: Any,
    ) -> PurchaseRequisitionItem:
        """Create a new requisition item instance."""
        return cls(
            requisition_id=requisition_id,
            product_id=product_id,
            quantity=quantity,
            **kwargs,
        )


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique order identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    supplier_id: Mapped[UUID] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Supplier ID",
    )
    order_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique order number",
    )
    status: Mapped[PurchaseOrderStatus] = mapped_column(
        SQLEnum(PurchaseOrderStatus),
        default=PurchaseOrderStatus.DRAFT,
        nullable=False,
        doc="Order status",
    )
    order_type: Mapped[PurchaseOrderType] = mapped_column(
        SQLEnum(PurchaseOrderType),
        default=PurchaseOrderType.STANDARD,
        nullable=False,
        doc="Order type",
    )
    order_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Order date",
    )
    expected_delivery_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Expected delivery date",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False,
        doc="Currency code",
    )
    exchange_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(19, 6),
        nullable=True,
        doc="Exchange rate to base currency",
    )
    subtotal: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Subtotal before tax",
    )
    tax_total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total tax amount",
    )
    discount_total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total discount amount",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Grand total",
    )
    shipping_address: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Shipping address",
    )
    billing_address: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Billing address",
    )
    shipping_method: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Shipping method",
    )
    payment_terms: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Payment terms",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the order",
    )
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved the order",
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
    )
    received_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who received the order",
    )
    received_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Receipt timestamp",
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
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    supplier: Mapped["Supplier"] = relationship(lazy="selectin")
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
    received_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[received_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["PurchaseOrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    receipts: Mapped[list["GoodsReceipt"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    returns: Mapped[list["PurchaseReturn"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_purchase_orders_organization_id", "organization_id"),
        Index("ix_purchase_orders_supplier_id", "supplier_id"),
        Index("ix_purchase_orders_order_number", "order_number"),
        UniqueConstraint("organization_id", "order_number", name="uq_purchase_orders_org_number"),
        Index("ix_purchase_orders_status", "status"),
        Index("ix_purchase_orders_order_date", "order_date"),
        Index("ix_purchase_orders_expected_delivery_date", "expected_delivery_date"),
        Index("ix_purchase_orders_created_at", "created_at"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_purchase_orders_currency_code"),
        CheckConstraint("exchange_rate IS NULL OR exchange_rate > 0", name="ck_purchase_orders_exchange_rate_positive"),
        CheckConstraint("subtotal >= 0 AND tax_total >= 0 AND discount_total >= 0 AND total >= 0", name="ck_purchase_orders_totals_non_negative"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        supplier_id: UUID,
        order_number: str,
        **kwargs: Any,
    ) -> PurchaseOrder:
        """Create a new purchase order instance."""
        return cls(
            organization_id=organization_id,
            supplier_id=supplier_id,
            order_number=order_number,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals based on items."""
        self.subtotal = sum(item.subtotal for item in self.items)
        self.tax_total = sum(item.tax_amount for item in self.items)
        self.discount_total = sum(item.discount_amount for item in self.items)
        self.total = self.subtotal + self.tax_total - self.discount_total

    def approve(self, approved_by: UUID) -> None:
        """Approve the order."""
        self.status = PurchaseOrderStatus.APPROVED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def send(self) -> None:
        """Mark the order as sent to supplier."""
        self.status = PurchaseOrderStatus.SENT

    def acknowledge(self) -> None:
        """Mark the order as acknowledged by supplier."""
        self.status = PurchaseOrderStatus.ACKNOWLEDGED

    def receive(self, received_by: UUID) -> None:
        """Mark the order as fully received."""
        self.status = PurchaseOrderStatus.RECEIVED
        self.received_by = received_by
        self.received_at = utc_now()

    def cancel(self) -> None:
        """Cancel the order."""
        self.status = PurchaseOrderStatus.CANCELLED

    def close(self) -> None:
        """Close the order."""
        self.status = PurchaseOrderStatus.CLOSED

    def is_fully_received(self) -> bool:
        """Check if all items are fully received."""
        return all(item.quantity_received >= item.quantity for item in self.items)

    def is_partially_received(self) -> bool:
        """Check if any items are partially received."""
        return any(0 < item.quantity_received < item.quantity for item in self.items)

    def __repr__(self) -> str:
        return f"<PurchaseOrder(id={self.id}, number={self.order_number})>"


class PurchaseOrderItem(Base):
    """Individual item within a purchase order."""

    __tablename__ = "purchase_order_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
        doc="Order ID",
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
        default=1,
        nullable=False,
        doc="Quantity ordered",
    )
    quantity_received: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity received",
    )
    quantity_returned: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity returned",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    discount_type: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        doc="Discount type (percentage, fixed)",
    )
    discount_value: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Discount value",
    )
    tax_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="Tax rate percentage",
    )
    subtotal: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Subtotal before discount and tax",
    )
    discount_amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Discount amount",
    )
    tax_amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Tax amount",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total after discount and tax",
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
    order: Mapped["PurchaseOrder"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_purchase_order_items_order_id", "order_id"),
        Index("ix_purchase_order_items_product_id", "product_id"),
        Index("ix_purchase_order_items_variant_id", "variant_id"),
        CheckConstraint("quantity > 0", name="ck_purchase_order_items_quantity_positive"),
        CheckConstraint("quantity_received >= 0 AND quantity_returned >= 0", name="ck_purchase_order_items_received_returned_non_negative"),
        CheckConstraint("quantity_returned <= quantity_received AND quantity_received <= quantity", name="ck_purchase_order_items_quantity_progression"),
        CheckConstraint("unit_price >= 0", name="ck_purchase_order_items_unit_price_non_negative"),
        CheckConstraint("discount_type IS NULL OR discount_type IN ('percentage', 'fixed')", name="ck_purchase_order_items_discount_type"),
        CheckConstraint("discount_value IS NULL OR discount_value >= 0", name="ck_purchase_order_items_discount_non_negative"),
        CheckConstraint("tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)", name="ck_purchase_order_items_tax_rate_range"),
        CheckConstraint("subtotal >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total >= 0", name="ck_purchase_order_items_totals_non_negative"),
    )

    @classmethod
    def create(
        cls,
        order_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> PurchaseOrderItem:
        """Create a new order item instance."""
        return cls(
            order_id=order_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals for this item."""
        self.subtotal = self.unit_price * self.quantity

        if self.discount_type == "percentage" and self.discount_value:
            self.discount_amount = self.subtotal * (self.discount_value / 100)
        elif self.discount_type == "fixed" and self.discount_value:
            self.discount_amount = self.discount_value * self.quantity
        else:
            self.discount_amount = Decimal(0)

        taxable_amount = self.subtotal - self.discount_amount
        if self.tax_rate:
            self.tax_amount = taxable_amount * (self.tax_rate / 100)
        else:
            self.tax_amount = Decimal(0)

        self.total = taxable_amount + self.tax_amount

    def remaining_to_receive(self) -> int:
        """Get the remaining quantity to receive."""
        return self.quantity - self.quantity_received

    def can_return(self) -> bool:
        """Check if the item can be returned."""
        return self.quantity_received > self.quantity_returned


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique receipt identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
        doc="Purchase order ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    receipt_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique receipt number",
    )
    status: Mapped[ReceiptStatus] = mapped_column(
        SQLEnum(ReceiptStatus),
        default=ReceiptStatus.PENDING,
        nullable=False,
        doc="Receipt status",
    )
    receipt_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Receipt date",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    received_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who received the goods",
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
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    order: Mapped["PurchaseOrder"] = relationship(back_populates="receipts")
    warehouse: Mapped["Warehouse"] = relationship(lazy="selectin", viewonly=True)
    received_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[received_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["GoodsReceiptItem"]] = relationship(
        back_populates="receipt",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_goods_receipts_organization_id", "organization_id"),
        Index("ix_goods_receipts_order_id", "order_id"),
        Index("ix_goods_receipts_warehouse_id", "warehouse_id"),
        Index("ix_goods_receipts_receipt_number", "receipt_number"),
        UniqueConstraint("organization_id", "receipt_number", name="uq_goods_receipts_org_number"),
        Index("ix_goods_receipts_status", "status"),
        Index("ix_goods_receipts_receipt_date", "receipt_date"),
        Index("ix_goods_receipts_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        order_id: UUID,
        warehouse_id: UUID,
        receipt_number: str,
        **kwargs: Any,
    ) -> GoodsReceipt:
        """Create a new goods receipt instance."""
        return cls(
            organization_id=organization_id,
            order_id=order_id,
            warehouse_id=warehouse_id,
            receipt_number=receipt_number,
            **kwargs,
        )

    def complete(self, received_by: UUID) -> None:
        """Complete the receipt."""
        self.status = ReceiptStatus.COMPLETED
        self.received_by = received_by

    def cancel(self) -> None:
        """Cancel the receipt."""
        self.status = ReceiptStatus.CANCELLED

    def __repr__(self) -> str:
        return f"<GoodsReceipt(id={self.id}, number={self.receipt_number})>"


class GoodsReceiptItem(Base):
    """Individual item within a goods receipt."""

    __tablename__ = "goods_receipt_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    receipt_id: Mapped[UUID] = mapped_column(
        ForeignKey("goods_receipts.id", ondelete="CASCADE"),
        nullable=False,
        doc="Receipt ID",
    )
    order_item_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_order_items.id", ondelete="CASCADE"),
        nullable=False,
        doc="Order item ID",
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
        doc="Quantity received",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Total amount",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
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
    receipt: Mapped["GoodsReceipt"] = relationship(back_populates="items")
    order_item: Mapped["PurchaseOrderItem"] = relationship(lazy="selectin", viewonly=True)
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_goods_receipt_items_receipt_id", "receipt_id"),
        Index("ix_goods_receipt_items_order_item_id", "order_item_id"),
        Index("ix_goods_receipt_items_product_id", "product_id"),
        Index("ix_goods_receipt_items_variant_id", "variant_id"),
        CheckConstraint("quantity > 0", name="ck_goods_receipt_items_quantity_positive"),
        CheckConstraint("unit_price >= 0 AND total >= 0", name="ck_goods_receipt_items_money_non_negative"),
    )

    @classmethod
    def create(
        cls,
        receipt_id: UUID,
        order_item_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> GoodsReceiptItem:
        """Create a new receipt item instance."""
        return cls(
            receipt_id=receipt_id,
            order_item_id=order_item_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            total=unit_price * quantity,
            **kwargs,
        )


class PurchaseReturn(Base):
    __tablename__ = "purchase_returns"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique return identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
        doc="Purchase order ID",
    )
    supplier_id: Mapped[UUID] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Supplier ID",
    )
    return_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique return number",
    )
    status: Mapped[ReturnStatus] = mapped_column(
        SQLEnum(ReturnStatus),
        default=ReturnStatus.PENDING,
        nullable=False,
        doc="Return status",
    )
    return_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Return date",
    )
    reason: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Return reason",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the return",
    )
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved the return",
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
    )
    credited_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Credit issuance timestamp",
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
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    order: Mapped["PurchaseOrder"] = relationship(back_populates="returns")
    supplier: Mapped["Supplier"] = relationship(lazy="selectin")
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
    items: Mapped[list["PurchaseReturnItem"]] = relationship(
        back_populates="return_",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_purchase_returns_organization_id", "organization_id"),
        Index("ix_purchase_returns_order_id", "order_id"),
        Index("ix_purchase_returns_supplier_id", "supplier_id"),
        Index("ix_purchase_returns_return_number", "return_number"),
        UniqueConstraint("organization_id", "return_number", name="uq_purchase_returns_org_number"),
        Index("ix_purchase_returns_status", "status"),
        Index("ix_purchase_returns_return_date", "return_date"),
        Index("ix_purchase_returns_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        order_id: UUID,
        supplier_id: UUID,
        return_number: str,
        reason: str,
        **kwargs: Any,
    ) -> PurchaseReturn:
        """Create a new purchase return instance."""
        return cls(
            organization_id=organization_id,
            order_id=order_id,
            supplier_id=supplier_id,
            return_number=return_number,
            reason=reason.strip(),
            **kwargs,
        )

    def approve(self, approved_by: UUID) -> None:
        """Approve the return."""
        self.status = ReturnStatus.APPROVED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def reject(self) -> None:
        """Reject the return."""
        self.status = ReturnStatus.REJECTED

    def mark_returned(self) -> None:
        """Mark the items as returned."""
        self.status = ReturnStatus.RETURNED

    def mark_credited(self) -> None:
        """Mark the return as credited."""
        self.status = ReturnStatus.CREDITED
        self.credited_at = utc_now()

    def cancel(self) -> None:
        """Cancel the return."""
        self.status = ReturnStatus.CANCELLED

    def __repr__(self) -> str:
        return f"<PurchaseReturn(id={self.id}, number={self.return_number})>"


class PurchaseReturnItem(Base):
    """Individual item within a purchase return."""

    __tablename__ = "purchase_return_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    return_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_returns.id", ondelete="CASCADE"),
        nullable=False,
        doc="Return ID",
    )
    order_item_id: Mapped[UUID] = mapped_column(
        ForeignKey("purchase_order_items.id", ondelete="CASCADE"),
        nullable=False,
        doc="Order item ID",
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
        doc="Quantity returned",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    total: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Total amount",
    )
    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Return reason for this item",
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
    return_: Mapped["PurchaseReturn"] = relationship(back_populates="items")
    order_item: Mapped["PurchaseOrderItem"] = relationship(lazy="selectin", viewonly=True)
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_purchase_return_items_return_id", "return_id"),
        Index("ix_purchase_return_items_order_item_id", "order_item_id"),
        Index("ix_purchase_return_items_product_id", "product_id"),
        Index("ix_purchase_return_items_variant_id", "variant_id"),
        CheckConstraint("quantity > 0", name="ck_purchase_return_items_quantity_positive"),
        CheckConstraint("unit_price >= 0 AND total >= 0", name="ck_purchase_return_items_money_non_negative"),
    )

    @classmethod
    def create(
        cls,
        return_id: UUID,
        order_item_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> PurchaseReturnItem:
        """Create a new return item instance."""
        return cls(
            return_id=return_id,
            order_item_id=order_item_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            total=unit_price * quantity,
            **kwargs,
        )
