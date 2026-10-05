"""Catalog module HTTP routes.

Provides REST API endpoints for catalog management with tenant isolation
and canonical Access authorization.
"""
from __future__ import annotations

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.logging import get_logger
from app.common.enums import ProductStatus
from app.modules.access.service import ActorContext
from app.modules.catalog.schemas import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryTreeResponse,
    CategoryUpdateRequest,
    PriceListCreateRequest,
    PriceListDetailResponse,
    PriceListEntryCreateRequest,
    PriceListEntryResponse,
    PriceListEntryUpdateRequest,
    PriceListResponse,
    PriceListUpdateRequest,
    ProductCreateRequest,
    ProductDetailResponse,
    ProductPriceResponse,
    ProductResponse,
    ProductUpdateRequest,
    ProductVariantCreateRequest,
    ProductVariantResponse,
    ProductVariantUpdateRequest,
)
from app.modules.catalog.service import CatalogService

logger = get_logger(__name__)

router = APIRouter(prefix="/catalog", tags=["Catalog"])


# ===== Category Endpoints =====

@router.post(
    "/categories",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[CategoryResponse],
    summary="Create a category",
    dependencies=[Depends(require_permission("catalog.category.create"))],
)
async def create_category(
    request_data: CategoryCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CategoryResponse]:
    """Create a new category."""
    service = CatalogService(session)

    category = await service.create_category(
        organization_id=organization_id,
        name=request_data.name,
        slug=request_data.slug,
        description=request_data.description,
        parent_id=request_data.parent_id,
        display_order=request_data.display_order,
        icon=request_data.icon,
        image_url=request_data.image_url,
        is_active=request_data.is_active,
        actor_id=actor.actor_id,
        metadata=request_data.metadata,
        request_organization_id=request_data.organization_id,
    )

    return APIResponse(
        data=CategoryResponse.model_validate(category),
        message="Category created successfully",
    )


@router.get(
    "/categories/tree",
    response_model=APIResponse[list[CategoryTreeResponse]],
    summary="Get category tree",
    dependencies=[Depends(require_permission("catalog.category.read"))],
)
async def get_category_tree(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[CategoryTreeResponse]]:
    """Get the category tree for an organization."""
    service = CatalogService(session)
    categories = await service.get_category_tree(organization_id)

    return APIResponse(
        data=[CategoryTreeResponse.model_validate(c) for c in categories],
        message="Category tree retrieved",
    )


@router.get(
    "/categories",
    response_model=APIResponse[PaginatedResponse[CategoryResponse]],
    summary="List categories",
    dependencies=[Depends(require_permission("catalog.category.read"))],
)
async def list_categories(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive categories"),
    parent_id: Optional[UUID] = Query(None, description="Filter by parent category"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[CategoryResponse]]:
    """List categories for an organization."""
    service = CatalogService(session)

    categories, total = await service.list_categories(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
        parent_id=parent_id,
    )

    response_data = PaginatedResponse[CategoryResponse].create(
        items=[CategoryResponse.model_validate(c) for c in categories],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.get(
    "/categories/{category_id}",
    response_model=APIResponse[CategoryResponse],
    summary="Get category details",
    dependencies=[Depends(require_permission("catalog.category.read"))],
)
async def get_category(
    category_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CategoryResponse]:
    """Get a category by ID."""
    service = CatalogService(session)
    category = await service.get_category(category_id, organization_id)

    return APIResponse(
        data=CategoryResponse.model_validate(category),
        message="Category retrieved",
    )


@router.patch(
    "/categories/{category_id}",
    response_model=APIResponse[CategoryResponse],
    summary="Update a category",
    dependencies=[Depends(require_permission("catalog.category.update"))],
)
async def update_category(
    category_id: UUID,
    request_data: CategoryUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[CategoryResponse]:
    """Update a category."""
    service = CatalogService(session)

    category = await service.update_category(
        category_id=category_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=CategoryResponse.model_validate(category),
        message="Category updated successfully",
    )


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a category",
    dependencies=[Depends(require_permission("catalog.category.delete"))],
)
async def delete_category(
    category_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a category."""
    service = CatalogService(session)
    await service.delete_category(category_id, organization_id)


# ===== Product Endpoints =====

@router.post(
    "/products",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ProductResponse],
    summary="Create a product",
    dependencies=[Depends(require_permission("catalog.product.create"))],
)
async def create_product(
    request_data: ProductCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductResponse]:
    """Create a new product."""
    service = CatalogService(session)

    product = await service.create_product(
        organization_id=organization_id,
        sku=request_data.sku,
        name=request_data.name,
        slug=request_data.slug,
        category_id=request_data.category_id,
        description=request_data.description,
        short_description=request_data.short_description,
        barcode=request_data.barcode,
        product_type=request_data.product_type,
        brand=request_data.brand,
        manufacturer=request_data.manufacturer,
        manufacturer_part_number=request_data.manufacturer_part_number,
        gtin=request_data.gtin,
        hs_code=request_data.hs_code,
        country_of_origin=request_data.country_of_origin,
        external_reference=request_data.external_reference,
        status=request_data.status,
        unit=request_data.unit,
        weight=request_data.weight,
        weight_unit=request_data.weight_unit,
        dimensions=request_data.dimensions,
        is_taxable=request_data.is_taxable,
        tax_rate=request_data.tax_rate,
        is_virtual=request_data.is_virtual,
        is_track_inventory=request_data.is_track_inventory,
        min_stock_level=request_data.min_stock_level,
        max_stock_level=request_data.max_stock_level,
        reorder_point=request_data.reorder_point,
        actor_id=actor.actor_id,
        metadata=request_data.metadata,
        request_organization_id=request_data.organization_id,
    )

    return APIResponse(
        data=ProductResponse.model_validate(product),
        message="Product created successfully",
    )


@router.get(
    "/products",
    response_model=APIResponse[PaginatedResponse[ProductResponse]],
    summary="List products",
    dependencies=[Depends(require_permission("catalog.product.read"))],
)
async def list_products(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[ProductStatus] = Query(None, description="Filter by status"),
    category_id: Optional[UUID] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search by name or SKU"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[ProductResponse]]:
    """List products for an organization."""
    service = CatalogService(session)

    products, total = await service.list_products(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        category_id=category_id,
        search=search,
    )

    response_data = PaginatedResponse[ProductResponse].create(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.get(
    "/products/{product_id}",
    response_model=APIResponse[ProductDetailResponse],
    summary="Get product details",
    dependencies=[Depends(require_permission("catalog.product.read"))],
)
async def get_product(
    product_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductDetailResponse]:
    """Get product details with variants."""
    service = CatalogService(session)

    product = await service.get_product(product_id, organization_id)
    variants = await service.list_variants(product_id, organization_id)

    response = ProductDetailResponse.model_validate(product)
    response.variants = [ProductVariantResponse.model_validate(v) for v in variants]

    return APIResponse(
        data=response,
        message="Product retrieved",
    )


@router.patch(
    "/products/{product_id}",
    response_model=APIResponse[ProductResponse],
    summary="Update a product",
    dependencies=[Depends(require_permission("catalog.product.update"))],
)
async def update_product(
    product_id: UUID,
    request_data: ProductUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductResponse]:
    """Update a product."""
    service = CatalogService(session)

    product = await service.update_product(
        product_id=product_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ProductResponse.model_validate(product),
        message="Product updated successfully",
    )


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a product",
    dependencies=[Depends(require_permission("catalog.product.delete"))],
)
async def delete_product(
    product_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Soft delete a product."""
    service = CatalogService(session)
    await service.delete_product(product_id, organization_id)


# ===== Product Variant Endpoints =====


@router.get(
    "/products/{product_id}/variants",
    response_model=APIResponse[list[ProductVariantResponse]],
    summary="List product variants",
    dependencies=[Depends(require_permission("catalog.variant.read"))],
)
async def list_variants(
    product_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[ProductVariantResponse]]:
    """List variants for a product."""
    service = CatalogService(session)
    variants = await service.list_variants(product_id, organization_id)

    return APIResponse(
        data=[ProductVariantResponse.model_validate(v) for v in variants],
        message="Variants retrieved",
    )


@router.post(
    "/products/{product_id}/variants",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ProductVariantResponse],
    summary="Create a product variant",
    dependencies=[Depends(require_permission("catalog.variant.create"))],
)
async def create_variant(
    product_id: UUID,
    request_data: ProductVariantCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductVariantResponse]:
    """Create a new product variant."""
    service = CatalogService(session)

    variant = await service.create_variant(
        organization_id=organization_id,
        product_id=product_id,
        sku=request_data.sku,
        name=request_data.name,
        attributes=request_data.attributes,
        price_adjustment=request_data.price_adjustment,
        cost_price=request_data.cost_price,
        weight=request_data.weight,
        image_url=request_data.image_url,
        is_active=request_data.is_active,
        actor_id=actor.actor_id,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=ProductVariantResponse.model_validate(variant),
        message="Variant created successfully",
    )


@router.get(
    "/variants/{variant_id}",
    response_model=APIResponse[ProductVariantResponse],
    summary="Get variant details",
    dependencies=[Depends(require_permission("catalog.variant.read"))],
)
async def get_variant(
    variant_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductVariantResponse]:
    """Get product variant details."""
    service = CatalogService(session)
    variant = await service.get_variant(variant_id, organization_id)

    return APIResponse(
        data=ProductVariantResponse.model_validate(variant),
        message="Variant retrieved",
    )


@router.patch(
    "/variants/{variant_id}",
    response_model=APIResponse[ProductVariantResponse],
    summary="Update a variant",
    dependencies=[Depends(require_permission("catalog.variant.update"))],
)
async def update_variant(
    variant_id: UUID,
    request_data: ProductVariantUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ProductVariantResponse]:
    """Update a product variant."""
    service = CatalogService(session)

    variant = await service.update_variant(
        variant_id=variant_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=ProductVariantResponse.model_validate(variant),
        message="Variant updated successfully",
    )


@router.delete(
    "/variants/{variant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a variant",
    dependencies=[Depends(require_permission("catalog.variant.delete"))],
)
async def delete_variant(
    variant_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a variant."""
    service = CatalogService(session)
    await service.delete_variant(variant_id, organization_id)


# ===== Price List Endpoints =====

@router.post(
    "/price-lists",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PriceListResponse],
    summary="Create a price list",
    dependencies=[Depends(require_permission("catalog.price_list.create"))],
)
async def create_price_list(
    request_data: PriceListCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PriceListResponse]:
    """Create a new price list."""
    service = CatalogService(session)

    price_list = await service.create_price_list(
        organization_id=organization_id,
        name=request_data.name,
        slug=request_data.slug,
        description=request_data.description,
        is_default=request_data.is_default,
        currency=request_data.currency,
        tax_inclusive=request_data.tax_inclusive,
        valid_from=request_data.valid_from,
        valid_to=request_data.valid_to,
        is_active=request_data.is_active,
        actor_id=actor.actor_id,
        metadata=request_data.metadata,
        request_organization_id=request_data.organization_id,
    )

    return APIResponse(
        data=PriceListResponse.model_validate(price_list),
        message="Price list created successfully",
    )


@router.get(
    "/price-lists",
    response_model=APIResponse[PaginatedResponse[PriceListResponse]],
    summary="List price lists",
    dependencies=[Depends(require_permission("catalog.price_list.read"))],
)
async def list_price_lists(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive price lists"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PriceListResponse]]:
    """List price lists for an organization."""
    service = CatalogService(session)

    price_lists, total = await service.list_price_lists(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_data = PaginatedResponse[PriceListResponse].create(
        items=[PriceListResponse.model_validate(pl) for pl in price_lists],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.get(
    "/price-lists/{price_list_id}",
    response_model=APIResponse[PriceListDetailResponse],
    summary="Get price list details",
    dependencies=[Depends(require_permission("catalog.price_list.read"))],
)
async def get_price_list(
    price_list_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PriceListDetailResponse]:
    """Get a price list by ID."""
    service = CatalogService(session)
    price_list = await service.get_price_list(price_list_id, organization_id)

    return APIResponse(
        data=PriceListDetailResponse.model_validate(price_list),
        message="Price list retrieved",
    )


@router.patch(
    "/price-lists/{price_list_id}",
    response_model=APIResponse[PriceListResponse],
    summary="Update a price list",
    dependencies=[Depends(require_permission("catalog.price_list.update"))],
)
async def update_price_list(
    price_list_id: UUID,
    request_data: PriceListUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PriceListResponse]:
    """Update a price list."""
    service = CatalogService(session)

    price_list = await service.update_price_list(
        price_list_id=price_list_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=PriceListResponse.model_validate(price_list),
        message="Price list updated successfully",
    )


@router.delete(
    "/price-lists/{price_list_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a price list",
    dependencies=[Depends(require_permission("catalog.price_list.delete"))],
)
async def delete_price_list(
    price_list_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a price list."""
    service = CatalogService(session)
    await service.delete_price_list(price_list_id, organization_id)


# ===== Price List Entry Endpoints =====


@router.get(
    "/price-lists/{price_list_id}/entries",
    response_model=APIResponse[PaginatedResponse[PriceListEntryResponse]],
    summary="List price list entries",
    dependencies=[Depends(require_permission("catalog.price_entry.read"))],
)
async def list_price_list_entries(
    price_list_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive price entries"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PriceListEntryResponse]]:
    """List entries in a price list."""
    service = CatalogService(session)
    entries, total = await service.list_price_list_entries(
        price_list_id=price_list_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_data = PaginatedResponse[PriceListEntryResponse].create(
        items=[PriceListEntryResponse.model_validate(entry) for entry in entries],
        total=total,
        pagination=pagination,
    )

    return APIResponse(data=response_data)


@router.post(
    "/price-lists/{price_list_id}/entries",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PriceListEntryResponse],
    summary="Add product to price list",
    dependencies=[Depends(require_permission("catalog.price_entry.create"))],
)
async def add_price_list_entry(
    price_list_id: UUID,
    request_data: PriceListEntryCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PriceListEntryResponse]:
    """Add a product to a price list."""
    service = CatalogService(session)

    entry = await service.add_price_list_entry(
        organization_id=organization_id,
        price_list_id=price_list_id,
        product_id=request_data.product_id,
        price=request_data.price,
        variant_id=request_data.variant_id,
        compare_at_price=request_data.compare_at_price,
        cost_price=request_data.cost_price,
        min_quantity=request_data.min_quantity,
        max_quantity=request_data.max_quantity,
        is_active=request_data.is_active,
        actor_id=actor.actor_id,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=PriceListEntryResponse.model_validate(entry),
        message="Product added to price list",
    )


@router.patch(
    "/price-list-entries/{entry_id}",
    response_model=APIResponse[PriceListEntryResponse],
    summary="Update price list entry",
    dependencies=[Depends(require_permission("catalog.price_entry.update"))],
)
async def update_price_list_entry(
    entry_id: UUID,
    request_data: PriceListEntryUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PriceListEntryResponse]:
    """Update a price list entry."""
    service = CatalogService(session)

    entry = await service.update_price_list_entry(
        entry_id=entry_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=PriceListEntryResponse.model_validate(entry),
        message="Price list entry updated successfully",
    )


@router.delete(
    "/price-list-entries/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete price list entry",
    dependencies=[Depends(require_permission("catalog.price_entry.delete"))],
)
async def delete_price_list_entry(
    entry_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a price list entry."""
    service = CatalogService(session)
    await service.delete_price_list_entry(entry_id, organization_id)


# ===== Product Price Endpoints =====

@router.get(
    "/products/{product_id}/prices",
    response_model=APIResponse[list[ProductPriceResponse]],
    summary="Get product prices",
    dependencies=[Depends(require_permission("catalog.price.read"))],
)
async def get_product_prices(
    product_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    variant_id: Optional[UUID] = Query(None, description="Variant ID"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[ProductPriceResponse]]:
    """Get all prices for a product across price lists."""
    service = CatalogService(session)

    prices = await service.get_product_prices(
        organization_id=organization_id,
        product_id=product_id,
        variant_id=variant_id,
    )

    return APIResponse(
        data=[ProductPriceResponse(**p) for p in prices],
        message="Product prices retrieved",
    )


@router.get(
    "/products/{product_id}/price",
    response_model=APIResponse[Optional[ProductPriceResponse]],
    summary="Get product price from default price list",
    dependencies=[Depends(require_permission("catalog.price.read"))],
)
async def get_product_price(
    product_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    variant_id: Optional[UUID] = Query(None, description="Variant ID"),
    price_list_id: Optional[UUID] = Query(None, description="Price list ID"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[Optional[ProductPriceResponse]]:
    """Get the price for a product from the default or specified price list."""
    service = CatalogService(session)

    price = await service.get_product_price(
        organization_id=organization_id,
        product_id=product_id,
        variant_id=variant_id,
        price_list_id=price_list_id,
    )

    if price:
        return APIResponse(
            data=ProductPriceResponse(**price),
            message="Product price retrieved",
        )

    return APIResponse(
        data=None,
        message="No price found for product",
    )
