"""Sales module SQLAlchemy ORM models.

Defines the database schema for sales management.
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

from app.common.enums import SalesOrderStatus, InvoiceStatus
from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base
from app.common.enums import (
    SalesQuotationStatus,
    FulfillmentStatus,
    DiscountType,
)

if TYPE_CHECKING:
    from app.modules.organization.models import Organization, Warehouse
    from app.modules.crm.models import Customer
    from app.modules.catalog.models import Product, ProductVariant
    from app.modules.identity.models import User


class SalesQuotation(Base):
    
    __tablename__ = "sales_quotations"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique quotation identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    quotation_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique quotation number",
    )
    status: Mapped[SalesQuotationStatus] = mapped_column(
        SQLEnum(SalesQuotationStatus),
        default=SalesQuotationStatus.DRAFT,
        nullable=False,
        doc="Quotation status",
    )
    valid_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Expiration date",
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
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    terms: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Terms and conditions",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the quotation",
    )
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who approved the quotation",
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Approval timestamp",
    )
    converted_order_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="SET NULL"),
        nullable=True,
        doc="Order ID if converted",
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
    customer: Mapped["Customer"] = relationship(lazy="selectin")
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
    converted_order: Mapped[Optional["SalesOrder"]] = relationship(
        foreign_keys=[converted_order_id],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["SalesQuotationItem"]] = relationship(
        back_populates="quotation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "quotation_number", name="uq_sales_quotations_org_number"),
        CheckConstraint("char_length(currency) = 3", name="ck_sales_quotations_currency_length"),
        CheckConstraint("exchange_rate IS NULL OR exchange_rate > 0", name="ck_sales_quotations_exchange_rate_positive"),
        CheckConstraint("subtotal >= 0", name="ck_sales_quotations_subtotal_non_negative"),
        CheckConstraint("tax_total >= 0", name="ck_sales_quotations_tax_total_non_negative"),
        CheckConstraint("discount_total >= 0", name="ck_sales_quotations_discount_total_non_negative"),
        CheckConstraint("total >= 0", name="ck_sales_quotations_total_non_negative"),
        Index("ix_sales_quotations_organization_id", "organization_id"),
        Index("ix_sales_quotations_customer_id", "customer_id"),
        Index("ix_sales_quotations_quotation_number", "quotation_number"),
        Index("ix_sales_quotations_status", "status"),
        Index("ix_sales_quotations_valid_until", "valid_until"),
        Index("ix_sales_quotations_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        quotation_number: str,
        **kwargs: Any,
    ) -> SalesQuotation:
        """Create a new sales quotation instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            quotation_number=quotation_number,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals based on items."""
        self.subtotal = sum(item.total for item in self.items)
        self.tax_total = sum(item.tax_amount for item in self.items)
        self.discount_total = sum(item.discount_amount for item in self.items)
        self.total = self.subtotal + self.tax_total - self.discount_total

    def accept(self) -> None:
        """Accept the quotation."""
        self.status = SalesQuotationStatus.ACCEPTED

    def reject(self) -> None:
        """Reject the quotation."""
        self.status = SalesQuotationStatus.REJECTED

    def convert(self, order_id: UUID) -> None:
        """Mark the quotation as converted."""
        self.status = SalesQuotationStatus.CONVERTED
        self.converted_order_id = order_id

    def expire(self) -> None:
        """Mark the quotation as expired."""
        self.status = SalesQuotationStatus.EXPIRED

    def is_expired(self) -> bool:
        """Check if the quotation is expired."""
        if self.valid_until is None:
            return False
        return utc_now() > self.valid_until

    def __repr__(self) -> str:
        return f"<SalesQuotation(id={self.id}, number={self.quotation_number})>"


class SalesQuotationItem(Base):
    """Individual item within a sales quotation."""

    __tablename__ = "sales_quotation_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    quotation_id: Mapped[UUID] = mapped_column(
        ForeignKey("sales_quotations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Quotation ID",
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
        doc="Quantity",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    discount_type: Mapped[Optional[DiscountType]] = mapped_column(
        SQLEnum(DiscountType),
        nullable=True,
        doc="Discount type",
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
    quotation: Mapped["SalesQuotation"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_sales_quotation_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_sales_quotation_items_unit_price_non_negative"),
        CheckConstraint("discount_value IS NULL OR discount_value >= 0", name="ck_sales_quotation_items_discount_value_non_negative"),
        CheckConstraint("tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)", name="ck_sales_quotation_items_tax_rate_range"),
        CheckConstraint("subtotal >= 0", name="ck_sales_quotation_items_subtotal_non_negative"),
        CheckConstraint("discount_amount >= 0", name="ck_sales_quotation_items_discount_amount_non_negative"),
        CheckConstraint("tax_amount >= 0", name="ck_sales_quotation_items_tax_amount_non_negative"),
        CheckConstraint("total >= 0", name="ck_sales_quotation_items_total_non_negative"),
        Index("ix_sales_quotation_items_quotation_id", "quotation_id"),
        Index("ix_sales_quotation_items_product_id", "product_id"),
        Index("ix_sales_quotation_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        quotation_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> SalesQuotationItem:
        """Create a new quotation item instance."""
        return cls(
            quotation_id=quotation_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals for this item."""
        self.subtotal = self.unit_price * self.quantity

        # Calculate discount
        if self.discount_type == DiscountType.PERCENTAGE and self.discount_value:
            self.discount_amount = self.subtotal * (self.discount_value / 100)
        elif self.discount_type == DiscountType.FIXED and self.discount_value:
            self.discount_amount = self.discount_value * self.quantity
        else:
            self.discount_amount = Decimal(0)

        # Calculate tax (on discounted amount)
        taxable_amount = self.subtotal - self.discount_amount
        if self.tax_rate:
            self.tax_amount = taxable_amount * (self.tax_rate / 100)
        else:
            self.tax_amount = Decimal(0)

        self.total = taxable_amount + self.tax_amount


class SalesOrder(Base):
    
    __tablename__ = "sales_orders"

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
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    order_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique order number",
    )
    status: Mapped[SalesOrderStatus] = mapped_column(
        SQLEnum(SalesOrderStatus),
        default=SalesOrderStatus.DRAFT,
        nullable=False,
        doc="Order status",
    )
    order_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Order date",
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
    paid_amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Amount paid",
    )
    balance_due: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Remaining balance",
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
    tracking_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Tracking number",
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
    customer: Mapped["Customer"] = relationship(lazy="selectin")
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
    items: Mapped[list["SalesOrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    fulfillments: Mapped[list["OrderFulfillment"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "order_number", name="uq_sales_orders_org_number"),
        CheckConstraint("char_length(currency) = 3", name="ck_sales_orders_currency_length"),
        CheckConstraint("exchange_rate IS NULL OR exchange_rate > 0", name="ck_sales_orders_exchange_rate_positive"),
        CheckConstraint("subtotal >= 0", name="ck_sales_orders_subtotal_non_negative"),
        CheckConstraint("tax_total >= 0", name="ck_sales_orders_tax_total_non_negative"),
        CheckConstraint("discount_total >= 0", name="ck_sales_orders_discount_total_non_negative"),
        CheckConstraint("total >= 0", name="ck_sales_orders_total_non_negative"),
        CheckConstraint("paid_amount >= 0", name="ck_sales_orders_paid_amount_non_negative"),
        CheckConstraint("balance_due >= 0", name="ck_sales_orders_balance_due_non_negative"),
        CheckConstraint("paid_amount <= total", name="ck_sales_orders_paid_not_above_total"),
        Index("ix_sales_orders_organization_id", "organization_id"),
        Index("ix_sales_orders_customer_id", "customer_id"),
        Index("ix_sales_orders_order_number", "order_number"),
        Index("ix_sales_orders_status", "status"),
        Index("ix_sales_orders_order_date", "order_date"),
        Index("ix_sales_orders_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        order_number: str,
        **kwargs: Any,
    ) -> SalesOrder:
        """Create a new sales order instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            order_number=order_number,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals based on items."""
        self.subtotal = sum(item.subtotal for item in self.items)
        self.tax_total = sum(item.tax_amount for item in self.items)
        self.discount_total = sum(item.discount_amount for item in self.items)
        self.total = self.subtotal + self.tax_total - self.discount_total
        self.balance_due = self.total - self.paid_amount

    def confirm(self) -> None:
        """Confirm the order."""
        self.status = SalesOrderStatus.CONFIRMED

    def approve(self, approved_by: UUID) -> None:
        """Approve the order."""
        self.status = SalesOrderStatus.CONFIRMED
        self.approved_by = approved_by
        self.approved_at = utc_now()

    def process(self) -> None:
        """Start processing the order."""
        self.status = SalesOrderStatus.PROCESSING

    def ship(self, tracking_number: Optional[str] = None) -> None:
        """Mark the order as shipped."""
        self.status = SalesOrderStatus.SHIPPED
        if tracking_number:
            self.tracking_number = tracking_number

    def deliver(self) -> None:
        """Mark the order as delivered."""
        self.status = SalesOrderStatus.DELIVERED

    def cancel(self) -> None:
        """Cancel the order."""
        self.status = SalesOrderStatus.CANCELLED

    def record_payment(self, amount: Decimal) -> None:
        """Record a payment against the order."""
        self.paid_amount += amount
        self.balance_due = self.total - self.paid_amount

    def is_fully_paid(self) -> bool:
        """Check if the order is fully paid."""
        return self.balance_due <= Decimal(0)

    def is_fully_shipped(self) -> bool:
        """Check if all items are shipped."""
        return all(item.quantity_shipped >= item.quantity for item in self.items)

    def __repr__(self) -> str:
        return f"<SalesOrder(id={self.id}, number={self.order_number})>"


class SalesOrderItem(Base):
    """Individual item within a sales order."""

    __tablename__ = "sales_order_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"),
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
    quantity_shipped: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity shipped",
    )
    quantity_invoiced: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Quantity invoiced",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    discount_type: Mapped[Optional[DiscountType]] = mapped_column(
        SQLEnum(DiscountType),
        nullable=True,
        doc="Discount type",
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
    order: Mapped["SalesOrder"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_sales_order_items_quantity_positive"),
        CheckConstraint("quantity_shipped >= 0", name="ck_sales_order_items_quantity_shipped_non_negative"),
        CheckConstraint("quantity_invoiced >= 0", name="ck_sales_order_items_quantity_invoiced_non_negative"),
        CheckConstraint("quantity_shipped <= quantity", name="ck_sales_order_items_quantity_shipped_not_above_quantity"),
        CheckConstraint("quantity_invoiced <= quantity", name="ck_sales_order_items_quantity_invoiced_not_above_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_sales_order_items_unit_price_non_negative"),
        CheckConstraint("discount_value IS NULL OR discount_value >= 0", name="ck_sales_order_items_discount_value_non_negative"),
        CheckConstraint("tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)", name="ck_sales_order_items_tax_rate_range"),
        CheckConstraint("subtotal >= 0", name="ck_sales_order_items_subtotal_non_negative"),
        CheckConstraint("discount_amount >= 0", name="ck_sales_order_items_discount_amount_non_negative"),
        CheckConstraint("tax_amount >= 0", name="ck_sales_order_items_tax_amount_non_negative"),
        CheckConstraint("total >= 0", name="ck_sales_order_items_total_non_negative"),
        Index("ix_sales_order_items_order_id", "order_id"),
        Index("ix_sales_order_items_product_id", "product_id"),
        Index("ix_sales_order_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        order_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> SalesOrderItem:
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

        # Calculate discount
        if self.discount_type == DiscountType.PERCENTAGE and self.discount_value:
            self.discount_amount = self.subtotal * (self.discount_value / 100)
        elif self.discount_type == DiscountType.FIXED and self.discount_value:
            self.discount_amount = self.discount_value * self.quantity
        else:
            self.discount_amount = Decimal(0)

        # Calculate tax (on discounted amount)
        taxable_amount = self.subtotal - self.discount_amount
        if self.tax_rate:
            self.tax_amount = taxable_amount * (self.tax_rate / 100)
        else:
            self.tax_amount = Decimal(0)

        self.total = taxable_amount + self.tax_amount

    def remaining_to_ship(self) -> int:
        """Get the remaining quantity to ship."""
        return self.quantity - self.quantity_shipped

    def remaining_to_invoice(self) -> int:
        """Get the remaining quantity to invoice."""
        return self.quantity - self.quantity_invoiced


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique invoice identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    order_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="SET NULL"),
        nullable=True,
        doc="Order ID (if invoice is for an order)",
    )
    invoice_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique invoice number",
    )
    status: Mapped[InvoiceStatus] = mapped_column(
        SQLEnum(InvoiceStatus),
        default=InvoiceStatus.DRAFT,
        nullable=False,
        doc="Invoice status",
    )
    invoice_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Invoice date",
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Due date",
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
    paid_amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Amount paid",
    )
    balance_due: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Remaining balance",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the invoice",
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
    customer: Mapped["Customer"] = relationship(lazy="selectin")
    order: Mapped[Optional["SalesOrder"]] = relationship(
        back_populates="invoices",
        lazy="selectin",
    )
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["InvoiceItem"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "invoice_number", name="uq_invoices_org_number"),
        CheckConstraint("char_length(currency) = 3", name="ck_invoices_currency_length"),
        CheckConstraint("exchange_rate IS NULL OR exchange_rate > 0", name="ck_invoices_exchange_rate_positive"),
        CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_non_negative"),
        CheckConstraint("tax_total >= 0", name="ck_invoices_tax_total_non_negative"),
        CheckConstraint("discount_total >= 0", name="ck_invoices_discount_total_non_negative"),
        CheckConstraint("total >= 0", name="ck_invoices_total_non_negative"),
        CheckConstraint("paid_amount >= 0", name="ck_invoices_paid_amount_non_negative"),
        CheckConstraint("balance_due >= 0", name="ck_invoices_balance_due_non_negative"),
        CheckConstraint("paid_amount <= total", name="ck_invoices_paid_not_above_total"),
        Index("ix_invoices_organization_id", "organization_id"),
        Index("ix_invoices_customer_id", "customer_id"),
        Index("ix_invoices_order_id", "order_id"),
        Index("ix_invoices_invoice_number", "invoice_number"),
        Index("ix_invoices_status", "status"),
        Index("ix_invoices_invoice_date", "invoice_date"),
        Index("ix_invoices_due_date", "due_date"),
        Index("ix_invoices_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        invoice_number: str,
        **kwargs: Any,
    ) -> Invoice:
        """Create a new invoice instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            invoice_number=invoice_number,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals based on items."""
        self.subtotal = sum(item.subtotal for item in self.items)
        self.tax_total = sum(item.tax_amount for item in self.items)
        self.discount_total = sum(item.discount_amount for item in self.items)
        self.total = self.subtotal + self.tax_total - self.discount_total
        self.balance_due = self.total - self.paid_amount

    def send(self) -> None:
        """Mark the invoice as sent."""
        self.status = InvoiceStatus.SENT

    def record_payment(self, amount: Decimal) -> None:
        """Record a payment against the invoice."""
        self.paid_amount += amount
        self.balance_due = self.total - self.paid_amount
        if self.balance_due <= Decimal(0):
            self.status = InvoiceStatus.PAID
        else:
            self.status = InvoiceStatus.PARTIALLY_PAID

    def is_overdue(self) -> bool:
        """Check if the invoice is overdue."""
        if self.status in [InvoiceStatus.PAID, InvoiceStatus.CANCELLED, InvoiceStatus.REFUNDED]:
            return False
        if self.due_date is None:
            return False
        return utc_now() > self.due_date

    def __repr__(self) -> str:
        return f"<Invoice(id={self.id}, number={self.invoice_number})>"


class InvoiceItem(Base):
    """Individual item within an invoice."""

    __tablename__ = "invoice_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    invoice_id: Mapped[UUID] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        doc="Invoice ID",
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
        doc="Quantity",
    )
    unit_price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Unit price",
    )
    discount_type: Mapped[Optional[DiscountType]] = mapped_column(
        SQLEnum(DiscountType),
        nullable=True,
        doc="Discount type",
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
    invoice: Mapped["Invoice"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        CheckConstraint("unit_price >= 0", name="ck_invoice_items_unit_price_non_negative"),
        CheckConstraint("discount_value IS NULL OR discount_value >= 0", name="ck_invoice_items_discount_value_non_negative"),
        CheckConstraint("tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)", name="ck_invoice_items_tax_rate_range"),
        CheckConstraint("subtotal >= 0", name="ck_invoice_items_subtotal_non_negative"),
        CheckConstraint("discount_amount >= 0", name="ck_invoice_items_discount_amount_non_negative"),
        CheckConstraint("tax_amount >= 0", name="ck_invoice_items_tax_amount_non_negative"),
        CheckConstraint("total >= 0", name="ck_invoice_items_total_non_negative"),
        Index("ix_invoice_items_invoice_id", "invoice_id"),
        Index("ix_invoice_items_product_id", "product_id"),
        Index("ix_invoice_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        invoice_id: UUID,
        product_id: UUID,
        quantity: int,
        unit_price: Decimal,
        **kwargs: Any,
    ) -> InvoiceItem:
        """Create a new invoice item instance."""
        return cls(
            invoice_id=invoice_id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            **kwargs,
        )

    def calculate_totals(self) -> None:
        """Calculate all totals for this item."""
        self.subtotal = self.unit_price * self.quantity

        if self.discount_type == DiscountType.PERCENTAGE and self.discount_value:
            self.discount_amount = self.subtotal * (self.discount_value / 100)
        elif self.discount_type == DiscountType.FIXED and self.discount_value:
            self.discount_amount = self.discount_value * self.quantity
        else:
            self.discount_amount = Decimal(0)

        taxable_amount = self.subtotal - self.discount_amount
        if self.tax_rate:
            self.tax_amount = taxable_amount * (self.tax_rate / 100)
        else:
            self.tax_amount = Decimal(0)

        self.total = taxable_amount + self.tax_amount


class OrderFulfillment(Base):
    __tablename__ = "order_fulfillments"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique fulfillment identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("sales_orders.id", ondelete="CASCADE"),
        nullable=False,
        doc="Order ID",
    )
    warehouse_id: Mapped[UUID] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"),
        nullable=False,
        doc="Warehouse ID",
    )
    fulfillment_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        doc="Unique fulfillment number",
    )
    status: Mapped[FulfillmentStatus] = mapped_column(
        SQLEnum(FulfillmentStatus),
        default=FulfillmentStatus.PENDING,
        nullable=False,
        doc="Fulfillment status",
    )
    shipping_method: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Shipping method",
    )
    tracking_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Tracking number",
    )
    shipping_cost: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Shipping cost",
    )
    shipped_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Shipment timestamp",
    )
    delivered_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Delivery timestamp",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the fulfillment",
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
    order: Mapped["SalesOrder"] = relationship(back_populates="fulfillments")
    warehouse: Mapped["Warehouse"] = relationship(lazy="selectin", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    items: Mapped[list["FulfillmentItem"]] = relationship(
        back_populates="fulfillment",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "fulfillment_number", name="uq_order_fulfillments_org_number"),
        CheckConstraint("shipping_cost IS NULL OR shipping_cost >= 0", name="ck_order_fulfillments_shipping_cost_non_negative"),
        CheckConstraint(
            "(status != 'SHIPPED' OR shipped_at IS NOT NULL) AND "
            "(status != 'DELIVERED' OR (shipped_at IS NOT NULL AND delivered_at IS NOT NULL))",
            name="ck_order_fulfillments_status_timestamps",
        ),
        Index("ix_order_fulfillments_organization_id", "organization_id"),
        Index("ix_order_fulfillments_order_id", "order_id"),
        Index("ix_order_fulfillments_warehouse_id", "warehouse_id"),
        Index("ix_order_fulfillments_fulfillment_number", "fulfillment_number"),
        Index("ix_order_fulfillments_status", "status"),
        Index("ix_order_fulfillments_shipped_at", "shipped_at"),
        Index("ix_order_fulfillments_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        order_id: UUID,
        warehouse_id: UUID,
        fulfillment_number: str,
        **kwargs: Any,
    ) -> OrderFulfillment:
        """Create a new fulfillment instance."""
        return cls(
            organization_id=organization_id,
            order_id=order_id,
            warehouse_id=warehouse_id,
            fulfillment_number=fulfillment_number,
            **kwargs,
        )

    def process(self) -> None:
        """Start processing the fulfillment."""
        self.status = FulfillmentStatus.PROCESSING

    def pick(self) -> None:
        """Mark as picking."""
        self.status = FulfillmentStatus.PICKING

    def pack(self) -> None:
        """Mark as packing."""
        self.status = FulfillmentStatus.PACKING

    def ship(self, tracking_number: Optional[str] = None) -> None:
        """Mark as shipped."""
        self.status = FulfillmentStatus.SHIPPED
        self.shipped_at = utc_now()
        if tracking_number:
            self.tracking_number = tracking_number

    def deliver(self) -> None:
        """Mark as delivered."""
        self.status = FulfillmentStatus.DELIVERED
        self.delivered_at = utc_now()

    def cancel(self) -> None:
        """Cancel the fulfillment."""
        self.status = FulfillmentStatus.CANCELLED

    def __repr__(self) -> str:
        return f"<OrderFulfillment(id={self.id}, number={self.fulfillment_number})>"


class FulfillmentItem(Base):
    """Individual item within an order fulfillment."""

    __tablename__ = "fulfillment_items"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique item identifier",
    )
    fulfillment_id: Mapped[UUID] = mapped_column(
        ForeignKey("order_fulfillments.id", ondelete="CASCADE"),
        nullable=False,
        doc="Fulfillment ID",
    )
    order_item_id: Mapped[UUID] = mapped_column(
        ForeignKey("sales_order_items.id", ondelete="CASCADE"),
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
        doc="Quantity shipped",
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
    fulfillment: Mapped["OrderFulfillment"] = relationship(back_populates="items")
    order_item: Mapped["SalesOrderItem"] = relationship(lazy="selectin", viewonly=True)
    product: Mapped["Product"] = relationship(lazy="selectin", viewonly=True)
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_fulfillment_items_quantity_positive"),
        Index("ix_fulfillment_items_fulfillment_id", "fulfillment_id"),
        Index("ix_fulfillment_items_order_item_id", "order_item_id"),
        Index("ix_fulfillment_items_product_id", "product_id"),
        Index("ix_fulfillment_items_variant_id", "variant_id"),
    )

    @classmethod
    def create(
        cls,
        fulfillment_id: UUID,
        order_item_id: UUID,
        product_id: UUID,
        quantity: int,
        **kwargs: Any,
    ) -> FulfillmentItem:
        """Create a new fulfillment item instance."""
        return cls(
            fulfillment_id=fulfillment_id,
            order_item_id=order_item_id,
            product_id=product_id,
            quantity=quantity,
            **kwargs,
        )
