"""Catalog module repository layer.

Provides data access operations for catalog entities with optimized queries.
"""
from __future__ import annotations

from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import ProductStatus
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.catalog.models import (
    Category,
    Product,
    ProductImage,
    ProductVariant,
    PriceList,
    PriceListEntry,
)

logger = get_logger(__name__)


class CategoryRepository:
    """Repository for Category database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: Async SQLAlchemy session.
        """
        self._session = session

    async def create(self, **kwargs: Any) -> Category:
        """Create a new category.

        Args:
            **kwargs: Category attributes.

        Returns:
            Created Category instance.
        """
        category = Category.create(**kwargs)
        self._session.add(category)
        await self._session.flush()
        logger.info("category_created", category_id=str(category.id))
        return category

    async def get_by_id(
        self,
        category_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Category]:
        """Get a category by ID.

        Args:
            category_id: Category UUID.

        Returns:
            Category instance or None if not found.
        """
        stmt = select(Category).where(Category.id == category_id)
        if organization_id:
            stmt = stmt.where(Category.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        category_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Category:
        """Get a category by ID or raise ResourceNotFoundError.

        Args:
            category_id: Category UUID.

        Returns:
            Category instance.

        Raises:
            ResourceNotFoundError: If category not found.
        """
        category = await self.get_by_id(category_id, organization_id)
        if category is None:
            raise ResourceNotFoundError("Category", str(category_id))
        return category

    async def get_by_slug(self, organization_id: UUID, slug: str) -> Optional[Category]:
        """Get a category by slug within an organization.

        Args:
            organization_id: Organization UUID.
            slug: Category slug.

        Returns:
            Category instance or None if not found.
        """
        stmt = select(Category).where(
            Category.organization_id == organization_id,
            Category.slug == slug,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_tree(self, organization_id: UUID) -> list[Category]:
        """Get the full category tree for an organization.

        Args:
            organization_id: Organization UUID.

        Returns:
            List of root categories with children loaded.
        """
        stmt = (
            select(Category)
            .where(
                Category.organization_id == organization_id,
                Category.parent_id.is_(None),
                Category.is_active.is_(True),
            )
            .options(selectinload(Category.children))
            .order_by(Category.display_order, Category.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
        parent_id: Optional[UUID] = None,
    ) -> Tuple[list[Category], int]:
        """Get categories for an organization with pagination.

        Args:
            organization_id: Organization UUID.
            limit: Maximum number of categories.
            offset: Number to skip.
            include_inactive: Whether to include inactive categories.
            parent_id: Filter by parent ID.

        Returns:
            Tuple of (categories, total_count).
        """
        conditions = [Category.organization_id == organization_id]
        if not include_inactive:
            conditions.append(Category.is_active.is_(True))
        if parent_id is not None:
            conditions.append(Category.parent_id == parent_id)

        # Count query
        count_stmt = select(func.count()).select_from(Category).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        # Data query
        stmt = (
            select(Category)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(Category.display_order, Category.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, category: Category, **kwargs: Any) -> Category:
        """Update a category.

        Args:
            category: Category instance to update.
            **kwargs: Attributes to update.

        Returns:
            Updated Category instance.
        """
        for key, value in kwargs.items():
            if hasattr(category, key):
                setattr(category, key, value)
        await self._session.flush()
        logger.info("category_updated", category_id=str(category.id))
        return category

    async def delete(self, category: Category) -> None:
        """Delete a category.

        Args:
            category: Category instance to delete.
        """
        await self._session.delete(category)
        await self._session.flush()
        logger.info("category_deleted", category_id=str(category.id))


class ProductRepository:
    """Repository for Product database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Product:
        """Create a new product."""
        product = Product.create(**kwargs)
        self._session.add(product)
        await self._session.flush()
        logger.info("product_created", product_id=str(product.id))
        return product

    async def get_by_id(
        self,
        product_id: UUID,
        organization_id: Optional[UUID] = None,
        include_deleted: bool = False,
    ) -> Optional[Product]:
        """Get a product by ID."""
        stmt = select(Product).where(Product.id == product_id)
        if organization_id:
            stmt = stmt.where(Product.organization_id == organization_id)
        if not include_deleted:
            stmt = stmt.where(Product.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        product_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Product:
        """Get a product by ID or raise ResourceNotFoundError."""
        product = await self.get_by_id(product_id, organization_id)
        if product is None:
            raise ResourceNotFoundError("Product", str(product_id))
        return product

    async def get_by_sku(self, organization_id: UUID, sku: str) -> Optional[Product]:
        """Get a product by SKU within an organization."""
        stmt = select(Product).where(
            Product.organization_id == organization_id,
            Product.sku == sku,
            Product.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, organization_id: UUID, slug: str) -> Optional[Product]:
        """Get a product by slug within an organization."""
        stmt = select(Product).where(
            Product.organization_id == organization_id,
            Product.slug == slug,
            Product.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_gtin(self, organization_id: UUID, gtin: str) -> Optional[Product]:
        """Get a product by GTIN within an organization."""
        stmt = select(Product).where(
            Product.organization_id == organization_id,
            Product.gtin == gtin,
            Product.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_external_reference(
        self,
        organization_id: UUID,
        external_reference: str,
    ) -> Optional[Product]:
        """Get a product by external ERP/PIM reference within an organization."""
        stmt = select(Product).where(
            Product.organization_id == organization_id,
            Product.external_reference == external_reference,
            Product.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ProductStatus] = None,
        category_id: Optional[UUID] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
    ) -> Tuple[list[Product], int]:
        """Get products for an organization with filters and pagination."""
        conditions = [Product.organization_id == organization_id]
        if not include_deleted:
            conditions.append(Product.deleted_at.is_(None))
        if status:
            conditions.append(Product.status == status)
        if category_id:
            conditions.append(Product.category_id == category_id)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Product.name.ilike(search_term),
                    Product.sku.ilike(search_term),
                    Product.barcode.ilike(search_term),
                    Product.gtin.ilike(search_term),
                    Product.brand.ilike(search_term),
                    Product.manufacturer_part_number.ilike(search_term),
                    Product.external_reference.ilike(search_term),
                )
            )

        # Count query
        count_stmt = select(func.count()).select_from(Product).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        # Data query with eager loading
        stmt = (
            select(Product)
            .where(and_(*conditions))
            .options(
                selectinload(Product.category),
                selectinload(Product.variants),
                selectinload(Product.images),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Product.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, product: Product, **kwargs: Any) -> Product:
        """Update a product."""
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        await self._session.flush()
        logger.info("product_updated", product_id=str(product.id))
        return product

    async def soft_delete(self, product: Product) -> None:
        """Soft delete a product."""
        product.soft_delete()
        await self._session.flush()
        logger.info("product_deleted", product_id=str(product.id))


class ProductVariantRepository:
    """Repository for ProductVariant database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> ProductVariant:
        """Create a new product variant."""
        variant = ProductVariant.create(**kwargs)
        self._session.add(variant)
        await self._session.flush()
        logger.info("variant_created", variant_id=str(variant.id))
        return variant

    async def get_by_id(
        self,
        variant_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[ProductVariant]:
        """Get a variant by ID."""
        stmt = select(ProductVariant).where(ProductVariant.id == variant_id)
        if organization_id:
            stmt = stmt.where(ProductVariant.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        variant_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> ProductVariant:
        """Get a variant by ID or raise ResourceNotFoundError."""
        variant = await self.get_by_id(variant_id, organization_id)
        if variant is None:
            raise ResourceNotFoundError("ProductVariant", str(variant_id))
        return variant

    async def get_by_sku(
        self,
        sku: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[ProductVariant]:
        """Get a variant by SKU."""
        stmt = select(ProductVariant).where(ProductVariant.sku == sku)
        if organization_id:
            stmt = stmt.where(ProductVariant.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_product(self, product_id: UUID) -> list[ProductVariant]:
        """Get all variants for a product."""
        stmt = select(ProductVariant).where(
            ProductVariant.product_id == product_id,
            ProductVariant.is_active.is_(True),
        ).order_by(ProductVariant.name)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, variant: ProductVariant, **kwargs: Any) -> ProductVariant:
        """Update a variant."""
        for key, value in kwargs.items():
            if hasattr(variant, key):
                setattr(variant, key, value)
        await self._session.flush()
        logger.info("variant_updated", variant_id=str(variant.id))
        return variant

    async def delete(self, variant: ProductVariant) -> None:
        """Delete a variant."""
        await self._session.delete(variant)
        await self._session.flush()
        logger.info("variant_deleted", variant_id=str(variant.id))


class ProductImageRepository:
    """Repository for ProductImage database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> ProductImage:
        """Create a new product image."""
        image = ProductImage(**kwargs)
        self._session.add(image)
        await self._session.flush()
        logger.info("image_created", image_id=str(image.id))
        return image

    async def get_by_id(self, image_id: UUID) -> Optional[ProductImage]:
        """Get an image by ID."""
        stmt = select(ProductImage).where(ProductImage.id == image_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_product(self, product_id: UUID) -> list[ProductImage]:
        """Get all images for a product."""
        stmt = select(ProductImage).where(
            ProductImage.product_id == product_id,
        ).order_by(ProductImage.is_primary.desc(), ProductImage.display_order)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def set_primary(self, product_id: UUID, image_id: UUID) -> None:
        """Set an image as the primary image for a product."""
        # Clear existing primary
        stmt = select(ProductImage).where(
            ProductImage.product_id == product_id,
            ProductImage.is_primary.is_(True),
        )
        result = await self._session.execute(stmt)
        for img in result.scalars().all():
            img.is_primary = False

        # Set new primary
        image = await self.get_by_id(image_id)
        if image:
            image.is_primary = True
            await self._session.flush()

    async def delete(self, image: ProductImage) -> None:
        """Delete an image."""
        await self._session.delete(image)
        await self._session.flush()
        logger.info("image_deleted", image_id=str(image.id))


class PriceListRepository:
    """Repository for PriceList database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> PriceList:
        """Create a new price list."""
        price_list = PriceList.create(**kwargs)
        self._session.add(price_list)
        await self._session.flush()
        logger.info("price_list_created", price_list_id=str(price_list.id))
        return price_list

    async def get_by_id(
        self,
        price_list_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[PriceList]:
        """Get a price list by ID."""
        stmt = (
            select(PriceList)
            .where(PriceList.id == price_list_id)
            .options(
                selectinload(PriceList.entries).selectinload(PriceListEntry.product),
                selectinload(PriceList.entries).selectinload(PriceListEntry.variant),
            )
        )
        if organization_id:
            stmt = stmt.where(PriceList.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        price_list_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> PriceList:
        """Get a price list by ID or raise ResourceNotFoundError."""
        price_list = await self.get_by_id(price_list_id, organization_id)
        if price_list is None:
            raise ResourceNotFoundError("PriceList", str(price_list_id))
        return price_list

    async def get_by_slug(self, organization_id: UUID, slug: str) -> Optional[PriceList]:
        """Get a price list by slug within an organization."""
        stmt = select(PriceList).where(
            PriceList.organization_id == organization_id,
            PriceList.slug == slug,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_default(self, organization_id: UUID) -> Optional[PriceList]:
        """Get the default price list for an organization."""
        stmt = select(PriceList).where(
            PriceList.organization_id == organization_id,
            PriceList.is_default.is_(True),
            PriceList.is_active.is_(True),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[PriceList], int]:
        """Get price lists for an organization with pagination."""
        conditions = [PriceList.organization_id == organization_id]
        if not include_inactive:
            conditions.append(PriceList.is_active.is_(True))

        count_stmt = select(func.count()).select_from(PriceList).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PriceList)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(PriceList.is_default.desc(), PriceList.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, price_list: PriceList, **kwargs: Any) -> PriceList:
        """Update a price list."""
        for key, value in kwargs.items():
            if hasattr(price_list, key):
                setattr(price_list, key, value)
        await self._session.flush()
        logger.info("price_list_updated", price_list_id=str(price_list.id))
        return price_list

    async def delete(self, price_list: PriceList) -> None:
        """Delete a price list."""
        await self._session.delete(price_list)
        await self._session.flush()
        logger.info("price_list_deleted", price_list_id=str(price_list.id))


class PriceListEntryRepository:
    """Repository for PriceListEntry database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> PriceListEntry:
        """Create a new price list entry."""
        entry = PriceListEntry(**kwargs)
        self._session.add(entry)
        await self._session.flush()
        logger.info("price_list_entry_created", entry_id=str(entry.id))
        return entry

    async def get_by_id(
        self,
        entry_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[PriceListEntry]:
        """Get an entry by ID."""
        stmt = (
            select(PriceListEntry)
            .where(PriceListEntry.id == entry_id)
            .options(
                selectinload(PriceListEntry.product),
                selectinload(PriceListEntry.variant),
            )
        )
        if organization_id:
            stmt = stmt.join(PriceList).where(PriceList.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        entry_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> PriceListEntry:
        """Get an entry by ID or raise ResourceNotFoundError."""
        entry = await self.get_by_id(entry_id, organization_id)
        if entry is None:
            raise ResourceNotFoundError("PriceListEntry", str(entry_id))
        return entry

    async def get_by_product(
        self,
        price_list_id: UUID,
        product_id: UUID,
    ) -> Optional[PriceListEntry]:
        """Get an entry for a product in a price list."""
        stmt = select(PriceListEntry).where(
            PriceListEntry.price_list_id == price_list_id,
            PriceListEntry.product_id == product_id,
            PriceListEntry.variant_id.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_variant(
        self,
        price_list_id: UUID,
        variant_id: UUID,
    ) -> Optional[PriceListEntry]:
        """Get an entry for a variant in a price list."""
        stmt = select(PriceListEntry).where(
            PriceListEntry.price_list_id == price_list_id,
            PriceListEntry.variant_id == variant_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_price_list(
        self,
        price_list_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[PriceListEntry], int]:
        """Get entries for a price list with pagination."""
        conditions = [PriceListEntry.price_list_id == price_list_id]
        if not include_inactive:
            conditions.append(PriceListEntry.is_active.is_(True))

        count_stmt = select(func.count()).select_from(PriceListEntry).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PriceListEntry)
            .where(and_(*conditions))
            .options(
                selectinload(PriceListEntry.product),
                selectinload(PriceListEntry.variant),
            )
            .offset(offset)
            .limit(limit)
            .order_by(PriceListEntry.product_id)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_product_prices(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
    ) -> list[dict[str, Any]]:
        """Get all prices for a product/variant across active price lists."""
        stmt = (
            select(PriceListEntry, PriceList)
            .join(PriceList, PriceListEntry.price_list_id == PriceList.id)
            .where(
                PriceList.organization_id == organization_id,
                PriceList.is_active.is_(True),
                PriceListEntry.is_active.is_(True),
                PriceListEntry.product_id == product_id,
            )
        )
        if variant_id:
            stmt = stmt.where(PriceListEntry.variant_id == variant_id)
        else:
            stmt = stmt.where(PriceListEntry.variant_id.is_(None))

        result = await self._session.execute(stmt)
        rows = result.all()

        return [
            {
                "product_id": product_id,
                "variant_id": variant_id,
                "price_list_id": entry.price_list_id,
                "price_list_name": price_list.name,
                "price": entry.price,
                "compare_at_price": entry.compare_at_price,
                "cost_price": entry.cost_price,
                "min_quantity": entry.min_quantity,
                "max_quantity": entry.max_quantity,
                "currency": price_list.currency,
                "tax_inclusive": price_list.tax_inclusive,
                "is_active": entry.is_active,
            }
            for entry, price_list in rows
        ]

    async def update(self, entry: PriceListEntry, **kwargs: Any) -> PriceListEntry:
        """Update an entry."""
        for key, value in kwargs.items():
            if hasattr(entry, key):
                setattr(entry, key, value)
        await self._session.flush()
        logger.info("price_list_entry_updated", entry_id=str(entry.id))
        return entry

    async def delete(self, entry: PriceListEntry) -> None:
        """Delete an entry."""
        await self._session.delete(entry)
        await self._session.flush()
        logger.info("price_list_entry_deleted", entry_id=str(entry.id))
