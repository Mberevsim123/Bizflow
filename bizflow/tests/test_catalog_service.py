from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.organization import models as organization_models  # noqa: F401
from app.core.exceptions import ResourceNotFoundError, TenantIsolationError, ValidationError
from app.modules.catalog.models import Category, PriceList, ProductVariant
from app.modules.catalog.schemas import (
    PriceListDetailResponse,
    PriceListEntryResponse,
    ProductPriceResponse,
)
from app.modules.catalog.service import CatalogService
from app.common.enums import ProductStatus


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

    async def get_by_gtin(self, organization_id: UUID, gtin: str):
        return None

    async def get_by_external_reference(self, organization_id: UUID, external_reference: str):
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


def test_price_list_entry_response_maps_product_identity_and_nullable_amounts() -> None:
    product_id = uuid4()
    now = datetime.now(timezone.utc)
    entry = SimpleNamespace(
        id=uuid4(),
        price_list_id=uuid4(),
        product_id=product_id,
        product_name="HP EliteBook 840 G8 Laptop",
        product_sku="ELEC-LAP-HP840G8-001",
        variant_id=None,
        variant_name=None,
        price=Decimal("500000.00"),
        compare_at_price=None,
        cost_price=None,
        min_quantity=1,
        max_quantity=None,
        is_active=True,
        metadata_=None,
        created_at=now,
        updated_at=now,
    )

    response = PriceListEntryResponse.model_validate(entry)

    assert response.product_name == "HP EliteBook 840 G8 Laptop"
    assert response.product_sku == "ELEC-LAP-HP840G8-001"
    assert response.variant_name is None
    assert response.price == Decimal("500000.00")
    assert response.compare_at_price is None
    assert response.cost_price is None
    assert response.max_quantity is None
    assert response.is_active is True


def test_price_list_detail_response_exposes_entry_count_entries_and_nullable_valid_to() -> None:
    now = datetime.now(timezone.utc)
    created = PriceList.create(
        organization_id=uuid4(),
        name="Standard Retail Price",
        slug="standard-retail-ngn",
        currency="NGN",
        is_default=True,
        tax_inclusive=False,
        valid_to=None,
    )
    created.id = uuid4()
    created.is_active = True
    created.created_at = now
    created.updated_at = now
    created.entries = []

    response = PriceListDetailResponse.model_validate(created)

    assert response.currency == "NGN"
    assert response.is_default is True
    assert response.tax_inclusive is False
    assert response.valid_to is None
    assert response.entry_count == 0
    assert response.entries == []


def test_product_price_response_preserves_decimal_strings_and_cost_price() -> None:
    response = ProductPriceResponse(
        product_id=uuid4(),
        variant_id=None,
        price=Decimal("500000.00"),
        compare_at_price=Decimal("550000.00"),
        cost_price=Decimal("420000.00"),
        currency="NGN",
        tax_inclusive=False,
        price_list_id=uuid4(),
        price_list_name="Standard Retail Price",
        min_quantity=1,
        max_quantity=None,
    )

    dumped = response.model_dump(mode="json")

    assert dumped["price"] == "500000.00"
    assert dumped["compare_at_price"] == "550000.00"
    assert dumped["cost_price"] == "420000.00"
    assert dumped["currency"] == "NGN"
    assert dumped["max_quantity"] is None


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
async def test_create_product_publishes_active_lifecycle_timestamp() -> None:
    organization_id = uuid4()
    service = build_service()
    service._product_repo = FakeProductRepository()

    product = await service.create_product(
        organization_id=organization_id,
        sku="abc",
        name="Widget",
        status=ProductStatus.ACTIVE,
    )

    assert product.status == ProductStatus.ACTIVE
    assert product.published_at is not None


@pytest.mark.asyncio
async def test_create_variant_does_not_accept_inventory_quantities() -> None:
    organization_id = uuid4()
    product_id = uuid4()
    service = build_service()
    service._product_repo = FakeProductRepository(
        {product_id: SimpleNamespace(id=product_id, organization_id=organization_id)}
    )
    service._variant_repo = FakeVariantRepository()

    variant = await service.create_variant(
        organization_id=organization_id,
        product_id=product_id,
        sku="variant-1",
        name="Variant",
        attributes={"size": "M"},
    )

    assert not hasattr(variant, "stock_quantity")
    assert not hasattr(variant, "reserved_quantity")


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
