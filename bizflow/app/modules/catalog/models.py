"""Catalog module SQLAlchemy ORM models.

Defines the database schema for product catalog management.
"""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import ProductStatus
from app.common.types import Money, PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.organization.models import Organization


class Category(Base):

    __tablename__ = "categories"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique category identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    parent_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        doc="Parent category ID (for hierarchical categories)",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Category name",
    )
    slug: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="URL-friendly category identifier",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Category description",
    )
    icon: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        doc="Icon identifier or emoji",
    )
    image_url: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        doc="Category image URL",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the category is active",
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Display order for sorting",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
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
    parent: Mapped[Optional["Category"]] = relationship(
        remote_side=[id],
        lazy="selectin",
    )
    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="category",
        lazy="selectin",
        viewonly=True,
    )

    __table_args__ = (
        Index("ix_categories_organization_id", "organization_id"),
        Index("ix_categories_parent_id", "parent_id"),
        Index("ix_categories_slug", "slug"),
        Index("ix_categories_is_active", "is_active"),
        Index("ix_categories_display_order", "display_order"),
        UniqueConstraint(
            "organization_id",
            "slug",
            name="uq_categories_organization_slug",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        slug: Optional[str] = None,
        description: Optional[str] = None,
        parent_id: Optional[UUID] = None,
        display_order: int = 0,
        **kwargs: Any,
    ) -> "Category":
        slug_source = slug or name
        clean_slug = re.sub(r"[^a-zA-Z0-9-]", "", slug_source.lower().replace(" ", "-"))
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            slug=clean_slug or "category",
            description=description.strip() if description else None,
            parent_id=parent_id,
            display_order=display_order,
            **kwargs,
        )

    def get_full_path(self) -> str:
        """Get the full category path.

        Returns:
            Full path string (e.g., "Electronics > Computers > Laptops").
        """
        if self.parent:
            return f"{self.parent.get_full_path()} > {self.name}"
        return self.name

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name={self.name}, slug={self.slug})>"


class Product(Base):
    __tablename__ = "products"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique product identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    category_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        doc="Product category ID",
    )
    sku: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Stock Keeping Unit (unique identifier)",
    )
    barcode: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        doc="Barcode/UPC/EAN",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Product name",
    )
    slug: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="URL-friendly product identifier",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Product description",
    )
    short_description: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Short product description",
    )
    status: Mapped[ProductStatus] = mapped_column(
        String(50),
        default=ProductStatus.DRAFT,
        nullable=False,
        doc="Product status",
    )
    unit: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        doc="Unit of measurement",
    )
    weight: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 3),
        nullable=True,
        doc="Product weight",
    )
    weight_unit: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        doc="Weight unit (kg, g, lb, oz)",
    )
    dimensions: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Product dimensions (length, width, height)",
    )
    is_taxable: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the product is taxable",
    )
    tax_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        doc="Tax rate percentage",
    )
    is_virtual: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether the product is virtual/digital",
    )
    is_track_inventory: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether to track inventory for this product",
    )
    min_stock_level: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Minimum stock level before alert",
    )
    max_stock_level: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Maximum stock level",
    )
    reorder_point: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Stock level at which to reorder",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional product metadata",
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
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Soft delete timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    category: Mapped[Optional["Category"]] = relationship(
        back_populates="products",
        lazy="selectin",
    )
    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    price_entries: Mapped[list["PriceListEntry"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_products_organization_id", "organization_id"),
        Index("ix_products_category_id", "category_id"),
        Index("ix_products_sku", "sku"),
        Index("ix_products_barcode", "barcode"),
        Index("ix_products_slug", "slug"),
        Index("ix_products_status", "status"),
        Index("ix_products_deleted_at", "deleted_at"),
        UniqueConstraint(
            "organization_id",
            "sku",
            name="uq_products_organization_sku",
        ),
        UniqueConstraint(
            "organization_id",
            "slug",
            name="uq_products_organization_slug",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        sku: str,
        name: str,
        slug: Optional[str] = None,
        category_id: Optional[UUID] = None,
        description: Optional[str] = None,
        status: ProductStatus = ProductStatus.DRAFT,
        **kwargs: Any,
    ) -> "Product":
        slug_source = slug or name
        clean_slug = re.sub(r"[^a-zA-Z0-9-]", "", slug_source.lower().replace(" ", "-"))
        return cls(
            organization_id=organization_id,
            sku=sku.strip().upper(),
            name=name.strip(),
            slug=clean_slug or "product",
            category_id=category_id,
            description=description,
            status=status,
            **kwargs,
        )

    def is_active(self) -> bool:
        """Check if the product is active and not deleted."""
        return self.status == ProductStatus.ACTIVE and self.deleted_at is None

    def is_deleted(self) -> bool:
        """Check if the product is soft-deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Soft delete the product."""
        self.deleted_at = utc_now()
        self.status = ProductStatus.DISCONTINUED

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name={self.name}, sku={self.sku})>"


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique variant identifier",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Parent product ID",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID for tenant-scoped variant uniqueness",
    )
    sku: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Variant SKU",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Variant name",
    )
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        doc="Variant attributes (e.g., {color: 'red', size: 'large'})",
    )
    price_adjustment: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Price adjustment from base price",
    )
    cost_price: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Cost price for this variant",
    )
    stock_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Current stock quantity",
    )
    reserved_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Reserved stock quantity",
    )
    low_stock_threshold: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Low stock alert threshold",
    )
    weight: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 3),
        nullable=True,
        doc="Variant weight",
    )
    image_url: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        doc="Variant image URL",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the variant is active",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional variant metadata",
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
    product: Mapped["Product"] = relationship(back_populates="variants")
    price_entries: Mapped[list["PriceListEntry"]] = relationship(
        back_populates="variant",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_product_variants_product_id", "product_id"),
        Index("ix_product_variants_organization_id", "organization_id"),
        Index("ix_product_variants_sku", "sku"),
        Index("ix_product_variants_is_active", "is_active"),
        UniqueConstraint("organization_id", "sku", name="uq_product_variants_org_sku"),
    )

    @classmethod
    def create(
        cls,
        product_id: UUID,
        organization_id: UUID,
        sku: str,
        name: str,
        attributes: dict[str, Any],
        **kwargs: Any,
    ) -> "ProductVariant":
        return cls(
            product_id=product_id,
            organization_id=organization_id,
            sku=sku.strip().upper(),
            name=name.strip(),
            attributes=attributes,
            **kwargs,
        )

    def available_stock(self) -> int:
        """Get available stock (total - reserved)."""
        return self.stock_quantity - self.reserved_quantity

    def is_in_stock(self) -> bool:
        """Check if the variant is in stock."""
        return self.available_stock() > 0

    def is_low_stock(self) -> bool:
        """Check if the variant is at low stock level."""
        if self.low_stock_threshold is None:
            return False
        return self.available_stock() <= self.low_stock_threshold

    def __repr__(self) -> str:
        return f"<ProductVariant(id={self.id}, sku={self.sku}, name={self.name})>"


class ProductImage(Base):

    __tablename__ = "product_images"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique image identifier",
    )
    product_id: Mapped[UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        doc="Product ID",
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("product_variants.id", ondelete="SET NULL"),
        nullable=True,
        doc="Variant ID (if variant-specific)",
    )
    url: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        doc="Image URL",
    )
    alt_text: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Alternative text for accessibility",
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is the primary image",
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Display order for sorting",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional image metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="images")
    variant: Mapped[Optional["ProductVariant"]] = relationship(lazy="selectin")

    __table_args__ = (
        Index("ix_product_images_product_id", "product_id"),
        Index("ix_product_images_variant_id", "variant_id"),
        Index("ix_product_images_is_primary", "is_primary"),
        Index("ix_product_images_display_order", "display_order"),
    )


class PriceList(Base):

    __tablename__ = "price_lists"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique price list identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Price list name",
    )
    slug: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="URL-friendly price list identifier",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Price list description",
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is the default price list",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="USD",
        nullable=False,
        doc="Currency code (ISO 4217)",
    )
    tax_inclusive: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether prices include tax",
    )
    valid_from: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Price list start date",
    )
    valid_to: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Price list end date",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the price list is active",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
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
    entries: Mapped[list["PriceListEntry"]] = relationship(
        back_populates="price_list",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_price_lists_organization_id", "organization_id"),
        Index("ix_price_lists_slug", "slug"),
        Index("ix_price_lists_is_default", "is_default"),
        Index("ix_price_lists_is_active", "is_active"),
        Index("ix_price_lists_valid_from", "valid_from"),
        Index("ix_price_lists_valid_to", "valid_to"),
        UniqueConstraint(
            "organization_id",
            "slug",
            name="uq_price_lists_organization_slug",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        slug: Optional[str] = None,
        description: Optional[str] = None,
        is_default: bool = False,
        currency: str = "USD",
        **kwargs: Any,
    ) -> "PriceList":
        slug_source = slug or name
        clean_slug = re.sub(r"[^a-zA-Z0-9-]", "", slug_source.lower().replace(" ", "-"))
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            slug=clean_slug or "price-list",
            description=description.strip() if description else None,
            is_default=is_default,
            currency=currency.upper(),
            **kwargs,
        )

    def is_valid(self) -> bool:
        """Check if the price list is currently valid.

        Returns:
            True if active and within date range.
        """
        now = utc_now()
        if self.valid_from and now < self.valid_from:
            return False
        if self.valid_to and now > self.valid_to:
            return False
        return self.is_active

    def __repr__(self) -> str:
        return f"<PriceList(id={self.id}, name={self.name}, slug={self.slug})>"


class PriceListEntry(Base):

    __tablename__ = "price_list_entries"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique entry identifier",
    )
    price_list_id: Mapped[UUID] = mapped_column(
        ForeignKey("price_lists.id", ondelete="CASCADE"),
        nullable=False,
        doc="Price list ID",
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
    price: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Price in the price list currency",
    )
    compare_at_price: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Compare at price (for sale/discount display)",
    )
    cost_price: Mapped[Optional[Money]] = mapped_column(
        Numeric(19, 4),
        nullable=True,
        doc="Cost price",
    )
    min_quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
        doc="Minimum quantity for this price",
    )
    max_quantity: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Maximum quantity for this price",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the entry is active",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional entry metadata",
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
    price_list: Mapped["PriceList"] = relationship(back_populates="entries")
    product: Mapped["Product"] = relationship(back_populates="price_entries")
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        back_populates="price_entries",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_price_list_entries_price_list_id", "price_list_id"),
        Index("ix_price_list_entries_product_id", "product_id"),
        Index("ix_price_list_entries_variant_id", "variant_id"),
        Index("ix_price_list_entries_is_active", "is_active"),
        UniqueConstraint(
            "price_list_id",
            "product_id",
            "variant_id",
            name="uq_price_list_entries_product_variant",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<PriceListEntry(id={self.id}, price={self.price}, "
            f"product_id={self.product_id})>"
        )
