from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.purchasing.service import PurchasingService


class FakeSession:
    def __init__(self) -> None:
        self.added = []

    def add(self, obj) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class FakeSupplierRepository:
    def __init__(self, suppliers: dict[UUID, SimpleNamespace]) -> None:
        self.suppliers = suppliers

    async def get_by_id_or_raise(self, supplier_id: UUID, organization_id: UUID):
        supplier = self.suppliers.get(supplier_id)
        if supplier is None or supplier.organization_id != organization_id:
            raise ResourceNotFoundError("Supplier", str(supplier_id))
        return supplier


class FakeProductRepository:
    def __init__(self, products: dict[UUID, SimpleNamespace]) -> None:
        self.products = products

    async def get_by_id_or_raise(self, product_id: UUID, organization_id: UUID):
        product = self.products.get(product_id)
        if product is None or product.organization_id != organization_id:
            raise ResourceNotFoundError("Product", str(product_id))
        return product


class FakeProductVariantRepository:
    def __init__(self, variants: dict[UUID, SimpleNamespace]) -> None:
        self.variants = variants

    async def get_by_id_or_raise(self, variant_id: UUID, organization_id: UUID):
        variant = self.variants.get(variant_id)
        if variant is None or variant.organization_id != organization_id:
            raise ResourceNotFoundError("ProductVariant", str(variant_id))
        return variant


class FakeOrderRepository:
    def __init__(self) -> None:
        self.created = False

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), items=[], calculate_totals=lambda: None, **kwargs)


def build_service() -> PurchasingService:
    return PurchasingService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_order_rejects_variant_from_different_product() -> None:
    organization_id = uuid4()
    supplier_id = uuid4()
    product_id = uuid4()
    variant_id = uuid4()
    service = build_service()
    order_repo = FakeOrderRepository()
    service._supplier_repo = FakeSupplierRepository(
        {supplier_id: SimpleNamespace(id=supplier_id, organization_id=organization_id)}
    )
    service._product_repo = FakeProductRepository(
        {product_id: SimpleNamespace(id=product_id, organization_id=organization_id)}
    )
    service._variant_repo = FakeProductVariantRepository(
        {variant_id: SimpleNamespace(id=variant_id, product_id=uuid4(), organization_id=organization_id)}
    )
    service._order_repo = order_repo

    with pytest.raises(ValidationError):
        await service.create_order(
            organization_id=organization_id,
            supplier_id=supplier_id,
            items=[
                {
                    "product_id": product_id,
                    "variant_id": variant_id,
                    "quantity": 1,
                    "unit_price": Decimal("10.00"),
                }
            ],
        )

    assert order_repo.created is False


@pytest.mark.asyncio
async def test_create_order_rejects_duplicate_product_variant_lines() -> None:
    organization_id = uuid4()
    supplier_id = uuid4()
    product_id = uuid4()
    service = build_service()
    service._supplier_repo = FakeSupplierRepository(
        {supplier_id: SimpleNamespace(id=supplier_id, organization_id=organization_id)}
    )

    with pytest.raises(ValidationError):
        await service.create_order(
            organization_id=organization_id,
            supplier_id=supplier_id,
            items=[
                {"product_id": product_id, "quantity": 1, "unit_price": Decimal("10.00")},
                {"product_id": product_id, "quantity": 2, "unit_price": Decimal("10.00")},
            ],
        )
