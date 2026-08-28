"""Catalog module — products, categories, price lists, and variants.

This module provides comprehensive product catalog management including:
- Hierarchical categories
- Products with SKU, barcode, and inventory tracking
- Product variants with attributes
- Price lists with currency and tiered pricing
- Product images
"""

from app.modules.catalog.models import (
    Category,
    Product,
    ProductVariant,
    ProductImage,
    PriceList,
    PriceListEntry,
)
from app.modules.catalog.routes import router
from app.modules.catalog.service import CatalogService
from app.modules.catalog.repository import (
    CategoryRepository,
    ProductRepository,
    ProductVariantRepository,
    ProductImageRepository,
    PriceListRepository,
    PriceListEntryRepository,
)
from app.modules.catalog.schemas import (
    CategoryCreateRequest,
    CategoryUpdateRequest,
    CategoryResponse,
    CategoryTreeResponse,
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductResponse,
    ProductDetailResponse,
    ProductVariantCreateRequest,
    ProductVariantUpdateRequest,
    ProductVariantResponse,
    ProductImageResponse,
    PriceListCreateRequest,
    PriceListUpdateRequest,
    PriceListResponse,
    PriceListEntryCreateRequest,
    PriceListEntryUpdateRequest,
    PriceListEntryResponse,
    ProductPriceResponse,
)

__all__ = [
    # Models
    "Category",
    "Product",
    "ProductVariant",
    "ProductImage",
    "PriceList",
    "PriceListEntry",
    # Routes
    "router",
    # Services
    "CatalogService",
    # Repositories
    "CategoryRepository",
    "ProductRepository",
    "ProductVariantRepository",
    "ProductImageRepository",
    "PriceListRepository",
    "PriceListEntryRepository",
    # Schemas
    "CategoryCreateRequest",
    "CategoryUpdateRequest",
    "CategoryResponse",
    "CategoryTreeResponse",
    "ProductCreateRequest",
    "ProductUpdateRequest",
    "ProductResponse",
    "ProductDetailResponse",
    "ProductVariantCreateRequest",
    "ProductVariantUpdateRequest",
    "ProductVariantResponse",
    "ProductImageResponse",
    "PriceListCreateRequest",
    "PriceListUpdateRequest",
    "PriceListResponse",
    "PriceListEntryCreateRequest",
    "PriceListEntryUpdateRequest",
    "PriceListEntryResponse",
    "ProductPriceResponse",
]