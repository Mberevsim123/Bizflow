"""Catalog module business logic layer.

Implements catalog domain operations with proper transaction management,
tenant isolation, and domain invariant validation.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.common.enums import ProductStatus
from app.core.exceptions import ConflictError, ResourceNotFoundError, TenantIsolationError, ValidationError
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

    @staticmethod
    def _normalize_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
        return {("metadata_" if key == "metadata" else key): value for key, value in kwargs.items()}

    @staticmethod
    def _ensure_request_organization(
        request_organization_id: Optional[UUID],
        organization_id: UUID,
    ) -> None:
        if request_organization_id and request_organization_id != organization_id:
            raise TenantIsolationError(
                "Request body organization_id must match the active organization context."
            )

    @staticmethod
    def _validate_stock_thresholds(
        min_stock_level: Optional[int] = None,
        max_stock_level: Optional[int] = None,
        reorder_point: Optional[int] = None,
    ) -> None:
        if (
            min_stock_level is not None
            and max_stock_level is not None
            and min_stock_level > max_stock_level
        ):
            raise ValidationError("Minimum stock level cannot exceed maximum stock level.")
        if (
            reorder_point is not None
            and max_stock_level is not None
            and reorder_point > max_stock_level
        ):
            raise ValidationError("Reorder point cannot exceed maximum stock level.")

    @staticmethod
    def _apply_product_lifecycle_defaults(kwargs: dict[str, Any]) -> None:
        status = kwargs.get("status")
        if status == ProductStatus.ACTIVE and kwargs.get("published_at") is None:
            kwargs["published_at"] = utc_now()
        if status == ProductStatus.DISCONTINUED and kwargs.get("discontinued_at") is None:
            kwargs["discontinued_at"] = utc_now()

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
        kwargs = self._normalize_kwargs(kwargs)
        request_organization_id = kwargs.pop("request_organization_id", None)
        self._ensure_request_organization(request_organization_id, organization_id)

        parent_id = kwargs.get("parent_id")
        if parent_id:
            await self._category_repo.get_by_id_or_raise(parent_id, organization_id)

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

    async def get_category(self, category_id: UUID, organization_id: UUID) -> Category:
        """Get a category by ID."""
        return await self._category_repo.get_by_id_or_raise(category_id, organization_id)

    async def update_category(
        self,
        category_id: UUID,
        organization_id: UUID,
        **kwargs: Any,
    ) -> Category:
        """Update a category."""
        kwargs = self._normalize_kwargs(kwargs)
        category = await self._category_repo.get_by_id_or_raise(category_id, organization_id)

        parent_id = kwargs.get("parent_id")
        if parent_id:
            if parent_id == category_id:
                raise ValidationError("A category cannot be its own parent.")
            parent = await self._category_repo.get_by_id_or_raise(parent_id, organization_id)
            while parent.parent_id:
                if parent.parent_id == category_id:
                    raise ValidationError("Category parent would create a cycle.")
                parent = await self._category_repo.get_by_id_or_raise(parent.parent_id, organization_id)

        if "slug" in kwargs and kwargs.get("slug"):
            existing = await self._category_repo.get_by_slug(
                category.organization_id,
                kwargs["slug"],
            )
            if existing and existing.id != category_id:
                raise ConflictError(f"Category with slug '{kwargs['slug']}' already exists")

        return await self._category_repo.update(category, **kwargs)

    async def delete_category(self, category_id: UUID, organization_id: UUID) -> None:
        """Delete a category."""
        category = await self._category_repo.get_by_id_or_raise(category_id, organization_id)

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
        kwargs = self._normalize_kwargs(kwargs)
        request_organization_id = kwargs.pop("request_organization_id", None)
        self._ensure_request_organization(request_organization_id, organization_id)
        self._validate_stock_thresholds(
            kwargs.get("min_stock_level"),
            kwargs.get("max_stock_level"),
            kwargs.get("reorder_point"),
        )
        if kwargs.get("product_type") in {"service", "digital"}:
            kwargs["is_virtual"] = True
            kwargs["is_track_inventory"] = False
        self._apply_product_lifecycle_defaults(kwargs)

        category_id = kwargs.get("category_id")
        if category_id:
            await self._category_repo.get_by_id_or_raise(category_id, organization_id)

        # Check SKU uniqueness
        existing = await self._product_repo.get_by_sku(organization_id, sku)
        if existing:
            raise ConflictError(f"Product with SKU '{sku}' already exists")

        if slug:
            existing = await self._product_repo.get_by_slug(organization_id, slug)
            if existing:
                raise ConflictError(f"Product with slug '{slug}' already exists")
        if kwargs.get("gtin"):
            existing = await self._product_repo.get_by_gtin(organization_id, kwargs["gtin"])
            if existing:
                raise ConflictError(f"Product with GTIN '{kwargs['gtin']}' already exists")
        if kwargs.get("external_reference"):
            existing = await self._product_repo.get_by_external_reference(
                organization_id,
                kwargs["external_reference"],
            )
            if existing:
                raise ConflictError(
                    f"Product with external reference '{kwargs['external_reference']}' already exists"
                )

        product = await self._product_repo.create(
            organization_id=organization_id,
            sku=sku,
            name=name,
            slug=slug,
            **kwargs,
        )

        logger.info("product_created", product_id=str(product.id), actor_id=str(actor_id) if actor_id else None)
        return product

    async def get_product(self, product_id: UUID, organization_id: UUID) -> Product:
        """Get a product by ID."""
        return await self._product_repo.get_by_id_or_raise(product_id, organization_id)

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

    async def search_products(
        self,
        organization_id: UUID,
        query: str,
        limit: int = 10,
        category_id: Optional[UUID] = None,
    ) -> list[Product]:
        """Search active tenant products for tool and internal read contracts."""
        products, _ = await self._product_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=0,
            category_id=category_id,
            search=query.strip(),
        )
        return products

    async def update_product(
        self,
        product_id: UUID,
        organization_id: UUID,
        **kwargs: Any,
    ) -> Product:
        """Update a product."""
        kwargs = self._normalize_kwargs(kwargs)
        product = await self._product_repo.get_by_id_or_raise(product_id, organization_id)
        self._validate_stock_thresholds(
            kwargs.get("min_stock_level", product.min_stock_level),
            kwargs.get("max_stock_level", product.max_stock_level),
            kwargs.get("reorder_point", product.reorder_point),
        )
        if kwargs.get("product_type") in {"service", "digital"}:
            kwargs["is_virtual"] = True
            kwargs["is_track_inventory"] = False
        if "status" in kwargs:
            self._apply_product_lifecycle_defaults(kwargs)

        category_id = kwargs.get("category_id")
        if category_id:
            await self._category_repo.get_by_id_or_raise(category_id, organization_id)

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
        if "gtin" in kwargs and kwargs.get("gtin"):
            existing = await self._product_repo.get_by_gtin(
                product.organization_id,
                kwargs["gtin"],
            )
            if existing and existing.id != product_id:
                raise ConflictError(f"Product with GTIN '{kwargs['gtin']}' already exists")
        if "external_reference" in kwargs and kwargs.get("external_reference"):
            existing = await self._product_repo.get_by_external_reference(
                product.organization_id,
                kwargs["external_reference"],
            )
            if existing and existing.id != product_id:
                raise ConflictError(
                    f"Product with external reference '{kwargs['external_reference']}' already exists"
                )

        return await self._product_repo.update(product, **kwargs)

    async def delete_product(self, product_id: UUID, organization_id: UUID) -> None:
        """Soft delete a product."""
        product = await self._product_repo.get_by_id_or_raise(product_id, organization_id)
        await self._product_repo.soft_delete(product)

    # ===== Variant Operations =====

    async def create_variant(
        self,
        organization_id: UUID,
        product_id: UUID,
        sku: str,
        name: str,
        attributes: dict[str, Any],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> ProductVariant:
        """Create a new product variant."""
        kwargs = self._normalize_kwargs(kwargs)
        product = await self._product_repo.get_by_id_or_raise(product_id, organization_id)

        existing = await self._variant_repo.get_by_sku(sku, product.organization_id)
        if existing:
            raise ConflictError(f"Variant with SKU '{sku}' already exists")

        variant = await self._variant_repo.create(
            product_id=product_id,
            organization_id=organization_id,
            sku=sku,
            name=name,
            attributes=attributes,
            **kwargs,
        )

        logger.info("variant_created", variant_id=str(variant.id), actor_id=str(actor_id) if actor_id else None)
        return variant

    async def get_variant(self, variant_id: UUID, organization_id: UUID) -> ProductVariant:
        """Get a variant by ID."""
        return await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)

    async def list_variants(self, product_id: UUID, organization_id: UUID) -> list[ProductVariant]:
        """List variants for a product."""
        await self._product_repo.get_by_id_or_raise(product_id, organization_id)
        return await self._variant_repo.get_by_product(product_id)

    async def update_variant(
        self,
        variant_id: UUID,
        organization_id: UUID,
        **kwargs: Any,
    ) -> ProductVariant:
        """Update a product variant."""
        kwargs = self._normalize_kwargs(kwargs)
        variant = await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)

        if "sku" in kwargs and kwargs.get("sku"):
            existing = await self._variant_repo.get_by_sku(kwargs["sku"], organization_id)
            if existing and existing.id != variant_id:
                raise ConflictError(f"Variant with SKU '{kwargs['sku']}' already exists")

        return await self._variant_repo.update(variant, **kwargs)

    async def delete_variant(self, variant_id: UUID, organization_id: UUID) -> None:
        """Delete a variant."""
        variant = await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)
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
        kwargs = self._normalize_kwargs(kwargs)
        request_organization_id = kwargs.pop("request_organization_id", None)
        self._ensure_request_organization(request_organization_id, organization_id)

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

    async def get_price_list(self, price_list_id: UUID, organization_id: UUID) -> PriceList:
        """Get a price list by ID."""
        return await self._price_list_repo.get_by_id_or_raise(price_list_id, organization_id)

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
        organization_id: UUID,
        **kwargs: Any,
    ) -> PriceList:
        """Update a price list."""
        kwargs = self._normalize_kwargs(kwargs)
        price_list = await self._price_list_repo.get_by_id_or_raise(
            price_list_id,
            organization_id,
        )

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

    async def delete_price_list(self, price_list_id: UUID, organization_id: UUID) -> None:
        """Delete a price list."""
        price_list = await self._price_list_repo.get_by_id_or_raise(
            price_list_id,
            organization_id,
        )

        # Domain Invariant Check: Cannot delete default price list
        if price_list.is_default:
            raise ValidationError("Cannot delete the default price list")

        await self._price_list_repo.delete(price_list)

    # ===== Price List Entry Operations =====

    async def list_price_list_entries(
        self,
        price_list_id: UUID,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[PriceListEntry], int]:
        """List price list entries with tenant-scoped price list access."""
        await self._price_list_repo.get_by_id_or_raise(price_list_id, organization_id)
        return await self._price_entry_repo.get_by_price_list(
            price_list_id=price_list_id,
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )

    async def add_price_list_entry(
        self,
        organization_id: UUID,
        price_list_id: UUID,
        product_id: UUID,
        price: float,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PriceListEntry:
        """Add a product to a price list."""
        kwargs = self._normalize_kwargs(kwargs)
        price_list = await self._price_list_repo.get_by_id_or_raise(
            price_list_id,
            organization_id,
        )

        product = await self._product_repo.get_by_id(product_id, organization_id)
        if not product:
            raise ResourceNotFoundError("Product", str(product_id))

        # Domain Invariant Check: Organization alignment
        if product.organization_id != price_list.organization_id:
            raise ValidationError("Product does not belong to the same organization")

        variant_id = kwargs.get("variant_id")
        if variant_id:
            variant = await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)
            if variant.product_id != product_id:
                raise ValidationError("Variant does not belong to the selected product.")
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
        entry.product = product
        if variant_id:
            entry.variant = variant

        logger.info("price_entry_created", entry_id=str(entry.id), actor_id=str(actor_id) if actor_id else None)
        return entry

    async def update_price_list_entry(
        self,
        entry_id: UUID,
        organization_id: UUID,
        **kwargs: Any,
    ) -> PriceListEntry:
        """Update a price list entry."""
        entry = await self._price_entry_repo.get_by_id_or_raise(entry_id, organization_id)
        if (
            kwargs.get("min_quantity", entry.min_quantity) is not None
            and kwargs.get("max_quantity", entry.max_quantity) is not None
            and kwargs.get("min_quantity", entry.min_quantity)
            > kwargs.get("max_quantity", entry.max_quantity)
        ):
            raise ValidationError("min_quantity must be less than or equal to max_quantity")
        kwargs = self._normalize_kwargs(kwargs)
        return await self._price_entry_repo.update(entry, **kwargs)

    async def delete_price_list_entry(self, entry_id: UUID, organization_id: UUID) -> None:
        """Delete a price list entry."""
        entry = await self._price_entry_repo.get_by_id_or_raise(entry_id, organization_id)
        await self._price_entry_repo.delete(entry)

    async def get_product_prices(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
    ) -> list[dict[str, Any]]:
        """Get all prices for a product/variant."""
        product = await self._product_repo.get_by_id(product_id, organization_id)
        if not product:
            raise ResourceNotFoundError("Product", str(product_id))

        if variant_id:
            variant = await self._variant_repo.get_by_id(variant_id, organization_id)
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
        product = await self._product_repo.get_by_id(product_id, organization_id)
        if not product:
            raise ResourceNotFoundError("Product", str(product_id))

        if not price_list_id:
            default = await self._price_list_repo.get_default(organization_id)
            if not default:
                return None
            price_list_id = default.id
        else:
            price_list = await self._price_list_repo.get_by_id(price_list_id, organization_id)
            if not price_list:
                raise ResourceNotFoundError("PriceList", str(price_list_id))

        if variant_id:
            variant = await self._variant_repo.get_by_id(variant_id, organization_id)
            if not variant or variant.product_id != product_id:
                raise ResourceNotFoundError("ProductVariant", str(variant_id))
            entry = await self._price_entry_repo.get_by_variant(price_list_id, variant_id)
        else:
            entry = await self._price_entry_repo.get_by_product(price_list_id, product_id)

        if not entry or not entry.is_active:
            return None

        price_list = await self._price_list_repo.get_by_id(price_list_id, organization_id)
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
