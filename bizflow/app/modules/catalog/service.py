"""Catalog module business logic layer.

Implements catalog domain operations with proper transaction management,
tenant isolation, and domain invariant validation.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import ProductStatus
from app.core.exceptions import ConflictError, ResourceNotFoundError, ValidationError
from app.core.logging import get_logger
from app.modules.catalog.models import Category, PriceList, PriceListEntry, Product, ProductVariant
from app.modules.catalog.repository import (
    CategoryRepository,
    PriceListEntryRepository,
    PriceListRepository,
    ProductImageRepository,
    ProductRepository,
    ProductVariantRepository,
)

logger = get_logger(__name__)


class CatalogService:
    """Catalog service handling domain logic and business invariants."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize catalog service."""
        self._session = session
        self._category_repo = CategoryRepository(session)
        self._product_repo = ProductRepository(session)
        self._variant_repo = ProductVariantRepository(session)
        self._image_repo = ProductImageRepository(session)
        self._price_list_repo = PriceListRepository(session)
        self._price_entry_repo = PriceListEntryRepository(session)

    # ===== Category Operations =====

    async def create_category(
        self,
        organization_id: UUID,
        name: str,
        slug: Optional[str] = None,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Category:
        """Create a new category."""
        if slug:
            existing = await self._category_repo.get_by_slug(organization_id, slug)
            if existing:
                raise ConflictError(f"Category with slug '{slug}' already exists")

        category = await self._category_repo.create(
            organization_id=organization_id,
            name=name,
            slug=slug,
            **kwargs,
        )

        logger.info("category_created", category_id=str(category.id), actor_id=str(actor_id) if actor_id else None)
        return category

    async def get_category_tree(self, organization_id: UUID) -> list[Category]:
        """Get the category tree for an organization."""
        return await self._category_repo.get_tree(organization_id)

    async def list_categories(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
        parent_id: Optional[UUID] = None,
    ) -> Tuple[list[Category], int]:
        """List categories for an organization with pagination."""
        return await self._category_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
            parent_id=parent_id,
        )

    async def get_category(self, category_id: UUID) -> Category:
        """Get a category by ID."""
        return await self._category_repo.get_by_id_or_raise(category_id)

    async def update_category(
        self,
        category_id: UUID,
        **kwargs: Any,
    ) -> Category:
        """Update a category."""
        category = await self._category_repo.get_by_id_or_raise(category_id)

        if "slug" in kwargs and kwargs.get("slug"):
            existing = await self._category_repo.get_by_slug(
                category.organization_id,
                kwargs["slug"],
            )
            if existing and existing.id != category_id:
                raise ConflictError(f"Category with slug '{kwargs['slug']}' already exists")

        return await self._category_repo.update(category, **kwargs)

    async def delete_category(self, category_id: UUID) -> None:
        """Delete a category."""
        category = await self._category_repo.get_by_id_or_raise(category_id)

        # Domain Invariant Check: Cannot delete category with active subcategories
        children, _ = await self._category_repo.get_by_organization(
            category.organization_id,
            parent_id=category_id,
            include_inactive=True,
        )
        if children:
            raise ValidationError("Cannot delete category with subcategories")

        # Domain Invariant Check: Cannot delete category containing products
        products, _ = await self._product_repo.get_by_organization(
            category.organization_id,
            category_id=category_id,
            include_deleted=True,
        )
        if products:
            raise ValidationError("Cannot delete category with products")

        await self._category_repo.delete(category)

    # ===== Product Operations =====

    async def create_product(
        self,
        organization_id: UUID,
        sku: str,
        name: str,
        slug: Optional[str] = None,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Product:
        """Create a new product."""
        # Check SKU uniqueness
        existing = await self._product_repo.get_by_sku(organization_id, sku)
        if existing:
            raise ConflictError(f"Product with SKU '{sku}' already exists")

        if slug:
            existing = await self._product_repo.get_by_slug(organization_id, slug)
            if existing:
                raise ConflictError(f"Product with slug '{slug}' already exists")

        product = await self._product_repo.create(
            organization_id=organization_id,
            sku=sku,
            name=name,
            slug=slug,
            **kwargs,
        )

        logger.info("product_created", product_id=str(product.id), actor_id=str(actor_id) if actor_id else None)
        return product

    async def get_product(self, product_id: UUID) -> Product:
        """Get a product by ID."""
        return await self._product_repo.get_by_id_or_raise(product_id)

    async def list_products(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ProductStatus] = None,
        category_id: Optional[UUID] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Product], int]:
        """List products for an organization with filters."""
        return await self._product_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            category_id=category_id,
            search=search,
        )

    async def update_product(
        self,
        product_id: UUID,
        **kwargs: Any,
    ) -> Product:
        """Update a product."""
        product = await self._product_repo.get_by_id_or_raise(product_id)

        if "sku" in kwargs and kwargs.get("sku"):
            existing = await self._product_repo.get_by_sku(
                product.organization_id,
                kwargs["sku"],
            )
            if existing and existing.id != product_id:
                raise ConflictError(f"Product with SKU '{kwargs['sku']}' already exists")

        if "slug" in kwargs and kwargs.get("slug"):
            existing = await self._product_repo.get_by_slug(
                product.organization_id,
                kwargs["slug"],
            )
            if existing and existing.id != product_id:
                raise ConflictError(f"Product with slug '{kwargs['slug']}' already exists")

        return await self._product_repo.update(product, **kwargs)

    async def delete_product(self, product_id: UUID) -> None:
        """Soft delete a product."""
        product = await self._product_repo.get_by_id_or_raise(product_id)
        await self._product_repo.soft_delete(product)

    # ===== Variant Operations =====

    async def create_variant(
        self,
        product_id: UUID,
        sku: str,
        name: str,
        attributes: dict[str, Any],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> ProductVariant:
        """Create a new product variant."""
        await self._product_repo.get_by_id_or_raise(product_id)

        existing = await self._variant_repo.get_by_sku(sku)
        if existing:
            raise ConflictError(f"Variant with SKU '{sku}' already exists")

        variant = await self._variant_repo.create(
            product_id=product_id,
            sku=sku,
            name=name,
            attributes=attributes,
            **kwargs,
        )

        logger.info("variant_created", variant_id=str(variant.id), actor_id=str(actor_id) if actor_id else None)
        return variant

    async def get_variant(self, variant_id: UUID) -> ProductVariant:
        """Get a variant by ID."""
        return await self._variant_repo.get_by_id_or_raise(variant_id)

    async def list_variants(self, product_id: UUID) -> list[ProductVariant]:
        """List variants for a product."""
        await self._product_repo.get_by_id_or_raise(product_id)
        return await self._variant_repo.get_by_product(product_id)

    async def update_variant(
        self,
        variant_id: UUID,
        **kwargs: Any,
    ) -> ProductVariant:
        """Update a product variant."""
        variant = await self._variant_repo.get_by_id_or_raise(variant_id)

        if "sku" in kwargs and kwargs.get("sku"):
            existing = await self._variant_repo.get_by_sku(kwargs["sku"])
            if existing and existing.id != variant_id:
                raise ConflictError(f"Variant with SKU '{kwargs['sku']}' already exists")

        return await self._variant_repo.update(variant, **kwargs)

    async def delete_variant(self, variant_id: UUID) -> None:
        """Delete a variant."""
        variant = await self._variant_repo.get_by_id_or_raise(variant_id)
        await self._variant_repo.delete(variant)

    # ===== Price List Operations =====

    async def create_price_list(
        self,
        organization_id: UUID,
        name: str,
        slug: Optional[str] = None,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PriceList:
        """Create a new price list."""
        if slug:
            existing = await self._price_list_repo.get_by_slug(organization_id, slug)
            if existing:
                raise ConflictError(f"Price list with slug '{slug}' already exists")

        if kwargs.get("is_default"):
            default = await self._price_list_repo.get_default(organization_id)
            if default:
                await self._price_list_repo.update(default, is_default=False)

        price_list = await self._price_list_repo.create(
            organization_id=organization_id,
            name=name,
            slug=slug,
            **kwargs,
        )

        logger.info("price_list_created", price_list_id=str(price_list.id), actor_id=str(actor_id) if actor_id else None)
        return price_list

    async def get_price_list(self, price_list_id: UUID) -> PriceList:
        """Get a price list by ID."""
        return await self._price_list_repo.get_by_id_or_raise(price_list_id)

    async def list_price_lists(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[PriceList], int]:
        """List price lists for an organization."""
        return await self._price_list_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )

    async def update_price_list(
        self,
        price_list_id: UUID,
        **kwargs: Any,
    ) -> PriceList:
        """Update a price list."""
        price_list = await self._price_list_repo.get_by_id_or_raise(price_list_id)

        if kwargs.get("is_default"):
            default = await self._price_list_repo.get_default(price_list.organization_id)
            if default and default.id != price_list_id:
                await self._price_list_repo.update(default, is_default=False)

        if "slug" in kwargs and kwargs.get("slug"):
            existing = await self._price_list_repo.get_by_slug(
                price_list.organization_id,
                kwargs["slug"],
            )
            if existing and existing.id != price_list_id:
                raise ConflictError(f"Price list with slug '{kwargs['slug']}' already exists")

        return await self._price_list_repo.update(price_list, **kwargs)

    async def delete_price_list(self, price_list_id: UUID) -> None:
        """Delete a price list."""
        price_list = await self._price_list_repo.get_by_id_or_raise(price_list_id)

        # Domain Invariant Check: Cannot delete default price list
        if price_list.is_default:
            raise ValidationError("Cannot delete the default price list")

        await self._price_list_repo.delete(price_list)

    # ===== Price List Entry Operations =====

    async def add_price_list_entry(
        self,
        price_list_id: UUID,
        product_id: UUID,
        price: float,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PriceListEntry:
        """Add a product to a price list."""
        price_list = await self._price_list_repo.get_by_id_or_raise(price_list_id)

        product = await self._product_repo.get_by_id(product_id)
        if not product:
            raise ResourceNotFoundError("Product", str(product_id))

        # Domain Invariant Check: Organization alignment
        if product.organization_id != price_list.organization_id:
            raise ValidationError("Product does not belong to the same organization")

        variant_id = kwargs.get("variant_id")
        if variant_id:
            existing = await self._price_entry_repo.get_by_variant(price_list_id, variant_id)
        else:
            existing = await self._price_entry_repo.get_by_product(price_list_id, product_id)

        if existing:
            raise ConflictError("Product already in price list")

        entry = await self._price_entry_repo.create(
            price_list_id=price_list_id,
            product_id=product_id,
            price=price,
            **kwargs,
        )

        logger.info("price_entry_created", entry_id=str(entry.id), actor_id=str(actor_id) if actor_id else None)
        return entry

    async def update_price_list_entry(
        self,
        entry_id: UUID,
        **kwargs: Any,
    ) -> PriceListEntry:
        """Update a price list entry."""
        entry = await self._price_entry_repo.get_by_id_or_raise(entry_id)
        return await self._price_entry_repo.update(entry, **kwargs)

    async def delete_price_list_entry(self, entry_id: UUID) -> None:
        """Delete a price list entry."""
        entry = await self._price_entry_repo.get_by_id_or_raise(entry_id)
        await self._price_entry_repo.delete(entry)

    async def get_product_prices(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
    ) -> list[dict[str, Any]]:
        """Get all prices for a product/variant."""
        product = await self._product_repo.get_by_id(product_id)
        if not product or product.organization_id != organization_id:
            raise ResourceNotFoundError("Product", str(product_id))

        if variant_id:
            variant = await self._variant_repo.get_by_id(variant_id)
            if not variant or variant.product_id != product_id:
                raise ResourceNotFoundError("ProductVariant", str(variant_id))

        return await self._price_entry_repo.get_product_prices(
            organization_id=organization_id,
            product_id=product_id,
            variant_id=variant_id,
        )

    async def get_product_price(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
        price_list_id: Optional[UUID] = None,
    ) -> Optional[dict[str, Any]]:
        """Get the price for a product/variant from a specific or default price list."""
        product = await self._product_repo.get_by_id(product_id)
        if not product or product.organization_id != organization_id:
            raise ResourceNotFoundError("Product", str(product_id))

        if not price_list_id:
            default = await self._price_list_repo.get_default(organization_id)
            if not default:
                return None
            price_list_id = default.id

        if variant_id:
            entry = await self._price_entry_repo.get_by_variant(price_list_id, variant_id)
        else:
            entry = await self._price_entry_repo.get_by_product(price_list_id, product_id)

        if not entry or not entry.is_active:
            return None

        price_list = await self._price_list_repo.get_by_id(price_list_id)
        if not price_list:
            return None

        return {
            "product_id": product_id,
            "variant_id": variant_id,
            "price": entry.price,
            "compare_at_price": entry.compare_at_price,
            "min_quantity": entry.min_quantity,
            "max_quantity": entry.max_quantity,
            "currency": price_list.currency,
            "tax_inclusive": price_list.tax_inclusive,
            "price_list_id": price_list.id,
            "price_list_name": price_list.name,
        }