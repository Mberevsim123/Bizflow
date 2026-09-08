from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.organization import models as organization_models  # noqa: F401
from app.core.exceptions import ResourceNotFoundError, TenantIsolationError, ValidationError
from app.modules.catalog.models import Category, PriceList, ProductVariant
from app.modules.catalog.service import CatalogService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeCategoryRepository:
    def __init__(self, categories: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.categories = categories or {}
        self.created_kwargs: dict | None = None

    async def create(self, **kwargs):
        self.created_kwargs = kwargs
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_id_or_raise(self, category_id: UUID, organization_id: UUID | None = None):
        category = self.categories.get(category_id)
        if not category or (organization_id and category.organization_id != organization_id):
            raise ResourceNotFoundError("Category", str(category_id))
        return category

    async def get_by_slug(self, organization_id: UUID, slug: str):
        return None

    async def update(self, category, **kwargs):
        for key, value in kwargs.items():
            setattr(category, key, value)
        return category


class FakeProductRepository:
    def __init__(self, products: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.products = products or {}

    async def create(self, **kwargs):
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_id(self, product_id: UUID, organization_id: UUID | None = None, **kwargs):
        product = self.products.get(product_id)
        if product and organization_id and product.organization_id != organization_id:
            return None
        return product

    async def get_by_id_or_raise(self, product_id: UUID, organization_id: UUID | None = None):
        product = await self.get_by_id(product_id, organization_id)
        if not product:
            raise ResourceNotFoundError("Product", str(product_id))
        return product

    async def get_by_sku(self, organization_id: UUID, sku: str):
        return None

    async def get_by_slug(self, organization_id: UUID, slug: str):
        return None


class FakeVariantRepository:
    def __init__(self, variants: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.variants = variants or {}

    async def get_by_id(self, variant_id: UUID, organization_id: UUID | None = None):
        variant = self.variants.get(variant_id)
        if variant and organization_id and variant.organization_id != organization_id:
            return None
        return variant

    async def get_by_id_or_raise(self, variant_id: UUID, organization_id: UUID | None = None):
        variant = await self.get_by_id(variant_id, organization_id)
        if not variant:
            raise ResourceNotFoundError("ProductVariant", str(variant_id))
        return variant

    async def get_by_sku(self, sku: str, organization_id: UUID | None = None):
        return None

    async def create(self, **kwargs):
        return SimpleNamespace(id=uuid4(), **kwargs)


class FakePriceListRepository:
    def __init__(self, price_lists: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.price_lists = price_lists or {}

    async def get_by_id_or_raise(self, price_list_id: UUID, organization_id: UUID | None = None):
        price_list = self.price_lists.get(price_list_id)
        if not price_list or (organization_id and price_list.organization_id != organization_id):
            raise ResourceNotFoundError("PriceList", str(price_list_id))
        return price_list

    async def get_default(self, organization_id: UUID):
        return None


class FakePriceEntryRepository:
    async def get_by_product(self, price_list_id: UUID, product_id: UUID):
        return None

    async def get_by_variant(self, price_list_id: UUID, variant_id: UUID):
        return None

    async def create(self, **kwargs):
        return SimpleNamespace(id=uuid4(), **kwargs)


def build_service() -> CatalogService:
    return CatalogService(FakeSession())  # type: ignore[arg-type]


def test_model_factories_generate_slugs_and_scope_variants() -> None:
    organization_id = uuid4()
    category = Category.create(organization_id=organization_id, name="Raw Materials")
    price_list = PriceList.create(organization_id=organization_id, name="Wholesale 2026")
    variant = ProductVariant.create(
        product_id=uuid4(),
        organization_id=organization_id,
        sku=" blue-xl ",
        name="Blue XL",
        attributes={"color": "blue", "size": "XL"},
    )

    assert category.slug == "raw-materials"
    assert price_list.slug == "wholesale-2026"
    assert variant.organization_id == organization_id
    assert variant.sku == "BLUE-XL"


@pytest.mark.asyncio
async def test_create_category_rejects_mismatched_body_organization() -> None:
    service = build_service()
    active_org_id = uuid4()

    with pytest.raises(TenantIsolationError):
        await service.create_category(
            organization_id=active_org_id,
            name="Hardware",
            request_organization_id=uuid4(),
        )


@pytest.mark.asyncio
async def test_update_category_rejects_parent_cycle() -> None:
    organization_id = uuid4()
    root_id = uuid4()
    child_id = uuid4()
    root = SimpleNamespace(id=root_id, organization_id=organization_id, parent_id=child_id)
    child = SimpleNamespace(id=child_id, organization_id=organization_id, parent_id=None)
    service = build_service()
    service._category_repo = FakeCategoryRepository({root_id: root, child_id: child})

    with pytest.raises(ValidationError, match="cycle"):
        await service.update_category(
            category_id=child_id,
            organization_id=organization_id,
            parent_id=root_id,
        )


@pytest.mark.asyncio
async def test_create_product_requires_category_in_same_tenant() -> None:
    organization_id = uuid4()
    other_category_id = uuid4()
    service = build_service()
    service._category_repo = FakeCategoryRepository(
        {other_category_id: SimpleNamespace(id=other_category_id, organization_id=uuid4())}
    )
    service._product_repo = FakeProductRepository()

    with pytest.raises(ResourceNotFoundError):
        await service.create_product(
            organization_id=organization_id,
            sku="abc",
            name="Widget",
            category_id=other_category_id,
        )


@pytest.mark.asyncio
async def test_create_variant_rejects_over_reserved_stock() -> None:
    organization_id = uuid4()
    product_id = uuid4()
    service = build_service()
    service._product_repo = FakeProductRepository(
        {product_id: SimpleNamespace(id=product_id, organization_id=organization_id)}
    )
    service._variant_repo = FakeVariantRepository()

    with pytest.raises(ValidationError, match="Reserved quantity"):
        await service.create_variant(
            organization_id=organization_id,
            product_id=product_id,
            sku="variant-1",
            name="Variant",
            attributes={"size": "M"},
            stock_quantity=1,
            reserved_quantity=2,
        )


@pytest.mark.asyncio
async def test_add_price_list_entry_requires_variant_to_belong_to_product() -> None:
    organization_id = uuid4()
    price_list_id = uuid4()
    product_id = uuid4()
    other_product_id = uuid4()
    variant_id = uuid4()
    service = build_service()
    service._price_list_repo = FakePriceListRepository(
        {price_list_id: SimpleNamespace(id=price_list_id, organization_id=organization_id)}
    )
    service._product_repo = FakeProductRepository(
        {product_id: SimpleNamespace(id=product_id, organization_id=organization_id)}
    )
    service._variant_repo = FakeVariantRepository(
        {
            variant_id: SimpleNamespace(
                id=variant_id,
                product_id=other_product_id,
                organization_id=organization_id,
            )
        }
    )
    service._price_entry_repo = FakePriceEntryRepository()

    with pytest.raises(ValidationError, match="Variant"):
        await service.add_price_list_entry(
            organization_id=organization_id,
            price_list_id=price_list_id,
            product_id=product_id,
            variant_id=variant_id,
            price=10,
        )
