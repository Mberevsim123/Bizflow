"""Catalog module Pydantic schemas for request/response validation."""
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.common.enums import ProductStatus


# ===== Base Schemas =====

class SlugMixin(BaseModel):
    """Mixin for slug validation.

    Intended to be inherited by schemas that define their own `slug`
    field (e.g. CategoryCreateRequest). `check_fields=False` is required
    because this validator targets a field that doesn't exist on
    SlugMixin itself — only on the subclasses that add it.
    """

    @field_validator("slug", mode="before", check_fields=False)
    @classmethod
    def validate_slug(cls, value: Optional[str]) -> Optional[str]:
        """Validate and normalize slug."""
        if value is None:
            return None
        import re
        slug = re.sub(r'[^a-zA-Z0-9-]', '', value.lower().replace(' ', '-'))
        if not slug:
            return None
        return slug


# ===== Category Schemas =====

class CategoryCreateRequest(SlugMixin):
    """Category creation request schema."""

    organization_id: UUID = Field(..., description="Organization ID")
    name: str = Field(..., min_length=1, max_length=255, description="Category name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    description: Optional[str] = Field(None, max_length=5000, description="Category description")
    parent_id: Optional[UUID] = Field(None, description="Parent category ID")
    display_order: int = Field(0, description="Display order")
    icon: Optional[str] = Field(None, max_length=50, description="Icon identifier")
    image_url: Optional[str] = Field(None, max_length=512, description="Image URL")
    is_active: bool = Field(True, description="Whether the category is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Validate name."""
        return value.strip()

    @model_validator(mode="after")
    def generate_slug_if_missing(self) -> "CategoryCreateRequest":
        """Generate slug from name if not provided."""
        if self.slug is None and self.name:
            import re
            self.slug = re.sub(r'[^a-zA-Z0-9-]', '', self.name.lower().replace(' ', '-'))
            if not self.slug:
                self.slug = "category"
        return self


class CategoryUpdateRequest(SlugMixin):
    """Category update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Category name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    description: Optional[str] = Field(None, max_length=5000, description="Category description")
    parent_id: Optional[UUID] = Field(None, description="Parent category ID")
    display_order: Optional[int] = Field(None, description="Display order")
    icon: Optional[str] = Field(None, max_length=50, description="Icon identifier")
    image_url: Optional[str] = Field(None, max_length=512, description="Image URL")
    is_active: Optional[bool] = Field(None, description="Whether the category is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

class CategoryResponse(BaseModel):
    """Category response schema."""

    id: UUID
    organization_id: UUID
    parent_id: Optional[UUID]
    name: str
    slug: str
    description: Optional[str]
    icon: Optional[str]
    image_url: Optional[str]
    is_active: bool
    display_order: int
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class CategoryTreeResponse(CategoryResponse):
    """Category tree response with children."""

    children: list["CategoryTreeResponse"] = Field(default_factory=list)
    product_count: Optional[int] = None


# ===== Product Schemas =====

class ProductCreateRequest(SlugMixin):
    """Product creation request schema."""

    organization_id: UUID = Field(..., description="Organization ID")
    sku: str = Field(..., min_length=1, max_length=50, description="Stock Keeping Unit")
    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    category_id: Optional[UUID] = Field(None, description="Category ID")
    description: Optional[str] = Field(None, max_length=5000, description="Product description")
    short_description: Optional[str] = Field(None, max_length=500, description="Short description")
    barcode: Optional[str] = Field(None, max_length=50, description="Barcode/UPC/EAN")
    product_type: str = Field("physical", max_length=30, description="Catalog product type")
    brand: Optional[str] = Field(None, max_length=120, description="Brand name")
    manufacturer: Optional[str] = Field(None, max_length=120, description="Manufacturer name")
    manufacturer_part_number: Optional[str] = Field(None, max_length=100, description="Manufacturer part number")
    gtin: Optional[str] = Field(None, min_length=8, max_length=14, description="Global Trade Item Number")
    hs_code: Optional[str] = Field(None, max_length=20, description="Harmonized System customs code")
    country_of_origin: Optional[str] = Field(None, min_length=2, max_length=2, description="ISO country of origin")
    external_reference: Optional[str] = Field(None, max_length=100, description="External ERP/PIM reference")
    status: ProductStatus = Field(ProductStatus.DRAFT, description="Product status")
    unit: Optional[str] = Field(None, max_length=20, description="Unit of measurement")
    weight: Optional[Decimal] = Field(None, description="Product weight")
    weight_unit: Optional[str] = Field(None, max_length=10, description="Weight unit")
    dimensions: Optional[dict] = Field(None, description="Product dimensions")
    is_taxable: bool = Field(True, description="Whether the product is taxable")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    is_virtual: bool = Field(False, description="Whether the product is virtual")
    is_track_inventory: bool = Field(True, description="Whether to track inventory")
    min_stock_level: Optional[int] = Field(None, ge=0, description="Minimum stock level")
    max_stock_level: Optional[int] = Field(None, ge=0, description="Maximum stock level")
    reorder_point: Optional[int] = Field(None, ge=0, description="Reorder point")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @field_validator(
        "brand",
        "manufacturer",
        "manufacturer_part_number",
        "gtin",
        "hs_code",
        "country_of_origin",
        "external_reference",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: Optional[str]) -> Optional[str]:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("product_type")
    @classmethod
    def validate_product_type(cls, value: str) -> str:
        product_type = value.strip().lower()
        allowed = {"physical", "service", "digital", "bundle", "component"}
        if product_type not in allowed:
            raise ValueError("product_type must be one of: physical, service, digital, bundle, component")
        return product_type

    @field_validator("country_of_origin")
    @classmethod
    def validate_country_of_origin(cls, value: Optional[str]) -> Optional[str]:
        return value.upper() if value else None

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str) -> str:
        """Validate and normalize SKU."""
        return value.strip().upper()

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Validate name."""
        return value.strip()

    @model_validator(mode="after")
    def generate_slug_if_missing(self) -> "ProductCreateRequest":
        """Generate slug from name if not provided."""
        if self.slug is None and self.name:
            import re
            self.slug = re.sub(r'[^a-zA-Z0-9-]', '', self.name.lower().replace(' ', '-'))
            if not self.slug:
                self.slug = "product"
        return self


class ProductUpdateRequest(SlugMixin):
    """Product update request schema."""

    sku: Optional[str] = Field(None, min_length=1, max_length=50, description="Stock Keeping Unit")
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Product name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    category_id: Optional[UUID] = Field(None, description="Category ID")
    description: Optional[str] = Field(None, max_length=5000, description="Product description")
    short_description: Optional[str] = Field(None, max_length=500, description="Short description")
    barcode: Optional[str] = Field(None, max_length=50, description="Barcode/UPC/EAN")
    product_type: Optional[str] = Field(None, max_length=30, description="Catalog product type")
    brand: Optional[str] = Field(None, max_length=120, description="Brand name")
    manufacturer: Optional[str] = Field(None, max_length=120, description="Manufacturer name")
    manufacturer_part_number: Optional[str] = Field(None, max_length=100, description="Manufacturer part number")
    gtin: Optional[str] = Field(None, min_length=8, max_length=14, description="Global Trade Item Number")
    hs_code: Optional[str] = Field(None, max_length=20, description="Harmonized System customs code")
    country_of_origin: Optional[str] = Field(None, min_length=2, max_length=2, description="ISO country of origin")
    external_reference: Optional[str] = Field(None, max_length=100, description="External ERP/PIM reference")
    status: Optional[ProductStatus] = Field(None, description="Product status")
    unit: Optional[str] = Field(None, max_length=20, description="Unit of measurement")
    weight: Optional[Decimal] = Field(None, description="Product weight")
    weight_unit: Optional[str] = Field(None, max_length=10, description="Weight unit")
    dimensions: Optional[dict] = Field(None, description="Product dimensions")
    is_taxable: Optional[bool] = Field(None, description="Whether the product is taxable")
    tax_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Tax rate percentage")
    is_virtual: Optional[bool] = Field(None, description="Whether the product is virtual")
    is_track_inventory: Optional[bool] = Field(None, description="Whether to track inventory")
    min_stock_level: Optional[int] = Field(None, ge=0, description="Minimum stock level")
    max_stock_level: Optional[int] = Field(None, ge=0, description="Maximum stock level")
    reorder_point: Optional[int] = Field(None, ge=0, description="Reorder point")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @field_validator(
        "brand",
        "manufacturer",
        "manufacturer_part_number",
        "gtin",
        "hs_code",
        "country_of_origin",
        "external_reference",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: Optional[str]) -> Optional[str]:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("product_type")
    @classmethod
    def validate_product_type(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        product_type = value.strip().lower()
        allowed = {"physical", "service", "digital", "bundle", "component"}
        if product_type not in allowed:
            raise ValueError("product_type must be one of: physical, service, digital, bundle, component")
        return product_type

    @field_validator("country_of_origin")
    @classmethod
    def validate_country_of_origin(cls, value: Optional[str]) -> Optional[str]:
        return value.upper() if value else None


class ProductResponse(BaseModel):
    """Product response schema."""

    id: UUID
    organization_id: UUID
    category_id: Optional[UUID]
    sku: str
    barcode: Optional[str]
    product_type: str
    name: str
    slug: str
    description: Optional[str]
    short_description: Optional[str]
    brand: Optional[str]
    manufacturer: Optional[str]
    manufacturer_part_number: Optional[str]
    gtin: Optional[str]
    hs_code: Optional[str]
    country_of_origin: Optional[str]
    external_reference: Optional[str]
    status: ProductStatus
    unit: Optional[str]
    weight: Optional[Decimal]
    weight_unit: Optional[str]
    dimensions: Optional[dict]
    is_taxable: bool
    tax_rate: Optional[Decimal]
    is_virtual: bool
    is_track_inventory: bool
    min_stock_level: Optional[int]
    max_stock_level: Optional[int]
    reorder_point: Optional[int]
    published_at: Optional[datetime]
    discontinued_at: Optional[datetime]
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class ProductDetailResponse(ProductResponse):
    """Detailed product response with relationships."""

    category: Optional[CategoryResponse] = None
    variants: list["ProductVariantResponse"] = Field(default_factory=list)
    images: list["ProductImageResponse"] = Field(default_factory=list)


# ===== Product Variant Schemas =====

class ProductVariantCreateRequest(BaseModel):
    """Product variant creation request schema."""

    sku: str = Field(..., min_length=1, max_length=50, description="Variant SKU")
    name: str = Field(..., min_length=1, max_length=255, description="Variant name")
    attributes: dict = Field(..., description="Variant attributes")
    price_adjustment: Optional[Decimal] = Field(None, description="Price adjustment")
    cost_price: Optional[Decimal] = Field(None, description="Cost price")
    weight: Optional[Decimal] = Field(None, description="Variant weight")
    image_url: Optional[str] = Field(None, max_length=512, description="Image URL")
    is_active: bool = Field(True, description="Whether the variant is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str) -> str:
        """Validate and normalize SKU."""
        return value.strip().upper()


class ProductVariantUpdateRequest(BaseModel):
    """Product variant update request schema."""

    sku: Optional[str] = Field(None, min_length=1, max_length=50, description="Variant SKU")
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Variant name")
    attributes: Optional[dict] = Field(None, description="Variant attributes")
    price_adjustment: Optional[Decimal] = Field(None, description="Price adjustment")
    cost_price: Optional[Decimal] = Field(None, description="Cost price")
    weight: Optional[Decimal] = Field(None, description="Variant weight")
    image_url: Optional[str] = Field(None, max_length=512, description="Image URL")
    is_active: Optional[bool] = Field(None, description="Whether the variant is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")


class ProductVariantResponse(BaseModel):
    """Product variant response schema."""

    id: UUID
    organization_id: UUID
    product_id: UUID
    sku: str
    name: str
    attributes: dict
    price_adjustment: Optional[Decimal]
    cost_price: Optional[Decimal]
    weight: Optional[Decimal]
    image_url: Optional[str]
    is_active: bool
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Product Image Schemas =====

class ProductImageResponse(BaseModel):
    """Product image response schema."""

    id: UUID
    product_id: UUID
    variant_id: Optional[UUID]
    url: str
    alt_text: Optional[str]
    is_primary: bool
    display_order: int
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


# ===== Price List Schemas =====

class PriceListCreateRequest(SlugMixin):
    """Price list creation request schema."""

    organization_id: UUID = Field(..., description="Organization ID")
    name: str = Field(..., min_length=1, max_length=255, description="Price list name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    description: Optional[str] = Field(None, max_length=5000, description="Price list description")
    is_default: bool = Field(False, description="Whether this is the default price list")
    currency: str = Field("USD", min_length=3, max_length=3, description="Currency code")
    tax_inclusive: bool = Field(False, description="Whether prices include tax")
    valid_from: Optional[datetime] = Field(None, description="Start date")
    valid_to: Optional[datetime] = Field(None, description="End date")
    is_active: bool = Field(True, description="Whether the price list is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        """Validate currency code."""
        return value.upper()

    @model_validator(mode="after")
    def validate_dates(self) -> "PriceListCreateRequest":
        """Validate that valid_from is before valid_to."""
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValueError("valid_from must be before valid_to")
        return self

    @model_validator(mode="after")
    def generate_slug_if_missing(self) -> "PriceListCreateRequest":
        """Generate slug from name if not provided."""
        if self.slug is None and self.name:
            import re
            self.slug = re.sub(r'[^a-zA-Z0-9-]', '', self.name.lower().replace(' ', '-'))
            if not self.slug:
                self.slug = "price-list"
        return self


class PriceListUpdateRequest(SlugMixin):
    """Price list update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Price list name")
    slug: Optional[str] = Field(None, min_length=1, max_length=255, description="URL-friendly identifier")
    description: Optional[str] = Field(None, max_length=5000, description="Price list description")
    is_default: Optional[bool] = Field(None, description="Whether this is the default price list")
    currency: Optional[str] = Field(None, min_length=3, max_length=3, description="Currency code")
    tax_inclusive: Optional[bool] = Field(None, description="Whether prices include tax")
    valid_from: Optional[datetime] = Field(None, description="Start date")
    valid_to: Optional[datetime] = Field(None, description="End date")
    is_active: Optional[bool] = Field(None, description="Whether the price list is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_dates(self) -> "PriceListUpdateRequest":
        """Validate that valid_from is before valid_to."""
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValueError("valid_from must be before valid_to")
        return self


class PriceListResponse(BaseModel):
    """Price list response schema."""

    id: UUID
    organization_id: UUID
    name: str
    slug: str
    description: Optional[str]
    is_default: bool
    currency: str
    tax_inclusive: bool
    valid_from: Optional[datetime]
    valid_to: Optional[datetime]
    is_active: bool
    entry_count: int = 0
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PriceListEntryCreateRequest(BaseModel):
    """Price list entry creation request schema."""

    product_id: UUID = Field(..., description="Product ID")
    variant_id: Optional[UUID] = Field(None, description="Variant ID")
    price: Decimal = Field(..., ge=0, description="Price")
    compare_at_price: Optional[Decimal] = Field(None, ge=0, description="Compare at price")
    cost_price: Optional[Decimal] = Field(None, ge=0, description="Cost price")
    min_quantity: int = Field(1, ge=1, description="Minimum quantity")
    max_quantity: Optional[int] = Field(None, ge=1, description="Maximum quantity")
    is_active: bool = Field(True, description="Whether the entry is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")

    @model_validator(mode="after")
    def validate_quantity_range(self) -> "PriceListEntryCreateRequest":
        """Validate that min_quantity is less than max_quantity."""
        if self.min_quantity and self.max_quantity and self.min_quantity > self.max_quantity:
            raise ValueError("min_quantity must be less than or equal to max_quantity")
        return self


class PriceListEntryUpdateRequest(BaseModel):
    """Price list entry update request schema."""

    price: Optional[Decimal] = Field(None, ge=0, description="Price")
    compare_at_price: Optional[Decimal] = Field(None, ge=0, description="Compare at price")
    cost_price: Optional[Decimal] = Field(None, ge=0, description="Cost price")
    min_quantity: Optional[int] = Field(None, ge=1, description="Minimum quantity")
    max_quantity: Optional[int] = Field(None, ge=1, description="Maximum quantity")
    is_active: Optional[bool] = Field(None, description="Whether the entry is active")
    metadata: Optional[dict] = Field(None, description="Additional metadata")


class PriceListEntryResponse(BaseModel):
    """Price list entry response schema."""

    id: UUID
    price_list_id: UUID
    product_id: UUID
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    variant_id: Optional[UUID]
    variant_name: Optional[str] = None
    price: Decimal
    compare_at_price: Optional[Decimal]
    cost_price: Optional[Decimal]
    min_quantity: int
    max_quantity: Optional[int]
    is_active: bool
    metadata: Optional[dict] = Field(
        None,
        validation_alias="metadata_",
        description="Additional metadata (ORM attribute is `metadata_`; JSON key stays `metadata`)",
    )
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PriceListDetailResponse(PriceListResponse):
    """Price list detail response with compact entry summaries."""

    entries: list[PriceListEntryResponse] = Field(default_factory=list)


class ProductPriceResponse(BaseModel):
    """Product price response schema."""

    product_id: UUID
    variant_id: Optional[UUID] = None
    price: Decimal
    compare_at_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    currency: str
    tax_inclusive: bool
    price_list_id: UUID
    price_list_name: str
    min_quantity: int = 1
    max_quantity: Optional[int] = None


# Forward references for nested schemas
CategoryTreeResponse.model_rebuild()
ProductDetailResponse.model_rebuild()
