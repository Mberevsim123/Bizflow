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
        CheckConstraint("parent_id IS NULL OR parent_id != id", name="ck_categories_not_self_parent"),
        Index("ix_categories_organization_id", "organization_id"),
        Index("ix_categories_parent_id", "parent_id"),
        Index("ix_categories_org_parent_active_order", "organization_id", "parent_id", "is_active", "display_order"),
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
    product_type: Mapped[str] = mapped_column(
        String(30),
        default="physical",
        nullable=False,
        doc="Catalog product type: physical, service, digital, bundle, or component",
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
    brand: Mapped[Optional[str]] = mapped_column(
        String(120),
        nullable=True,
        doc="Brand name",
    )
    manufacturer: Mapped[Optional[str]] = mapped_column(
        String(120),
        nullable=True,
        doc="Manufacturer name",
    )
    manufacturer_part_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Manufacturer part number",
    )
    gtin: Mapped[Optional[str]] = mapped_column(
        String(14),
        nullable=True,
        doc="Global Trade Item Number",
    )
    hs_code: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        doc="Harmonized System customs classification code",
    )
    country_of_origin: Mapped[Optional[str]] = mapped_column(
        String(2),
        nullable=True,
        doc="ISO 3166-1 alpha-2 country of origin",
    )
    external_reference: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="External ERP/PIM reference",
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
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="First publish timestamp",
    )
    discontinued_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Discontinuation timestamp",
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
        CheckConstraint("tax_rate IS NULL OR (tax_rate >= 0 AND tax_rate <= 100)", name="ck_products_tax_rate_range"),
        CheckConstraint("weight IS NULL OR weight >= 0", name="ck_products_weight_non_negative"),
        CheckConstraint("min_stock_level IS NULL OR min_stock_level >= 0", name="ck_products_min_stock_non_negative"),
        CheckConstraint("max_stock_level IS NULL OR max_stock_level >= 0", name="ck_products_max_stock_non_negative"),
        CheckConstraint("reorder_point IS NULL OR reorder_point >= 0", name="ck_products_reorder_point_non_negative"),
        CheckConstraint(
            "min_stock_level IS NULL OR max_stock_level IS NULL OR min_stock_level <= max_stock_level",
            name="ck_products_min_stock_lte_max_stock",
        ),
        CheckConstraint(
            "reorder_point IS NULL OR max_stock_level IS NULL OR reorder_point <= max_stock_level",
            name="ck_products_reorder_point_lte_max_stock",
        ),
        CheckConstraint(
            "product_type IN ('physical', 'service', 'digital', 'bundle', 'component')",
            name="ck_products_product_type_valid",
        ),
        CheckConstraint(
            "(status = 'discontinued' AND discontinued_at IS NOT NULL) OR (status != 'discontinued')",
            name="ck_products_discontinued_status_sync",
        ),
        Index("ix_products_organization_id", "organization_id"),
        Index("ix_products_category_id", "category_id"),
        Index("ix_products_org_status_deleted", "organization_id", "status", "deleted_at"),
        Index("ix_products_org_category_status", "organization_id", "category_id", "status"),
        Index("ix_products_sku", "sku"),
        Index("ix_products_barcode", "barcode"),
        Index("ix_products_gtin", "gtin"),
        Index("ix_products_brand", "brand"),
        Index("ix_products_external_reference", "external_reference"),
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
        UniqueConstraint(
            "organization_id",
            "gtin",
            name="uq_products_organization_gtin",
        ),
        UniqueConstraint(
            "organization_id",
            "external_reference",
            name="uq_products_organization_external_reference",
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
        self.discontinued_at = self.discontinued_at or self.deleted_at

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
        CheckConstraint("cost_price IS NULL OR cost_price >= 0", name="ck_product_variants_cost_price_non_negative"),
        CheckConstraint("weight IS NULL OR weight >= 0", name="ck_product_variants_weight_non_negative"),
        Index("ix_product_variants_product_id", "product_id"),
        Index("ix_product_variants_organization_id", "organization_id"),
        Index("ix_product_variants_org_product_active", "organization_id", "product_id", "is_active"),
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
        Index("ix_product_images_product_order", "product_id", "display_order"),
        Index("ix_product_images_is_primary", "is_primary"),
        Index("ix_product_images_display_order", "display_order"),
        Index(
            "uix_product_images_primary_per_product",
            "product_id",
            unique=True,
            postgresql_where=text("is_primary = TRUE"),
        ),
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

    @property
    def entry_count(self) -> int:
        """Return the number of entries loaded for response summaries."""
        return len(self.entries or [])

    __table_args__ = (
        Index("ix_price_lists_organization_id", "organization_id"),
        Index("ix_price_lists_org_active_default", "organization_id", "is_active", "is_default"),
        Index("ix_price_lists_slug", "slug"),
        Index("ix_price_lists_is_default", "is_default"),
        Index("ix_price_lists_is_active", "is_active"),
        Index("ix_price_lists_valid_from", "valid_from"),
        Index("ix_price_lists_valid_to", "valid_to"),
        Index(
            "uix_price_lists_default_per_org",
            "organization_id",
            unique=True,
            postgresql_where=text("is_default = TRUE"),
        ),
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
    product: Mapped["Product"] = relationship(back_populates="price_entries", lazy="selectin")
    variant: Mapped[Optional["ProductVariant"]] = relationship(
        back_populates="price_entries",
        lazy="selectin",
    )

    @property
    def product_name(self) -> Optional[str]:
        """Expose compact product identity for API responses."""
        return self.product.name if self.product else None

    @property
    def product_sku(self) -> Optional[str]:
        """Expose compact product SKU for API responses."""
        return self.product.sku if self.product else None

    @property
    def variant_name(self) -> Optional[str]:
        """Expose compact variant identity for API responses."""
        return self.variant.name if self.variant else None

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_price_list_entries_price_non_negative"),
        CheckConstraint("compare_at_price IS NULL OR compare_at_price >= 0", name="ck_price_list_entries_compare_price_non_negative"),
        CheckConstraint("cost_price IS NULL OR cost_price >= 0", name="ck_price_list_entries_cost_price_non_negative"),
        CheckConstraint("min_quantity >= 1", name="ck_price_list_entries_min_quantity_positive"),
        CheckConstraint("max_quantity IS NULL OR max_quantity >= min_quantity", name="ck_price_list_entries_quantity_range"),
        Index("ix_price_list_entries_price_list_id", "price_list_id"),
        Index("ix_price_list_entries_product_id", "product_id"),
        Index("ix_price_list_entries_variant_id", "variant_id"),
        Index("ix_price_list_entries_list_product_active", "price_list_id", "product_id", "is_active"),
        Index("ix_price_list_entries_is_active", "is_active"),
        Index(
            "uix_price_list_entries_base_product",
            "price_list_id",
            "product_id",
            unique=True,
            postgresql_where=text("variant_id IS NULL AND is_active = TRUE"),
        ),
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
