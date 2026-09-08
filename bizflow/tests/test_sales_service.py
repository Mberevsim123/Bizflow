from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.enums import SalesOrderStatus
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.sales.service import SalesService


class FakeSession:
    def __init__(self) -> None:
        self.added = []

    def add(self, obj) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class FakeCustomerRepository:
    def __init__(self, customers: dict[UUID, SimpleNamespace]) -> None:
        self.customers = customers

    async def get_by_id_or_raise(self, customer_id: UUID, organization_id: UUID):
        customer = self.customers.get(customer_id)
        if customer is None or customer.organization_id != organization_id:
            raise ResourceNotFoundError("Customer", str(customer_id))
        return customer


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
    def __init__(self, order: SimpleNamespace | None = None) -> None:
        self.order = order
        self.created = False

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), items=[], calculate_totals=lambda: None, **kwargs)

    async def get_by_id_or_raise(self, order_id: UUID, organization_id: UUID):
        if self.order is None or self.order.id != order_id or self.order.organization_id != organization_id:
            raise ResourceNotFoundError("SalesOrder", str(order_id))
        return self.order


class FakeInvoiceRepository:
    def __init__(self) -> None:
        self.created = False

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), items=[], calculate_totals=lambda: None, **kwargs)


class FakeOrderItem:
    def __init__(self) -> None:
        self.id = uuid4()
        self.product_id = uuid4()
        self.variant_id = None
        self.quantity = 1
        self.quantity_invoiced = 1
        self.unit_price = Decimal("10.00")
        self.discount_type = None
        self.discount_value = None
        self.tax_rate = None
        self.metadata_ = None

    def remaining_to_invoice(self) -> int:
        return self.quantity - self.quantity_invoiced


def build_service() -> SalesService:
    return SalesService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_order_requires_customer_in_current_organization() -> None:
    organization_id = uuid4()
    customer_id = uuid4()
    product_id = uuid4()
    service = build_service()
    order_repo = FakeOrderRepository()
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=uuid4())}
    )
    service._order_repo = order_repo

    with pytest.raises(ResourceNotFoundError):
        await service.create_order(
            organization_id=organization_id,
            customer_id=customer_id,
            items=[{"product_id": product_id, "quantity": 1, "unit_price": Decimal("10.00")}],
        )

    assert order_repo.created is False


@pytest.mark.asyncio
async def test_create_order_rejects_variant_from_different_product() -> None:
    organization_id = uuid4()
    customer_id = uuid4()
    product_id = uuid4()
    variant_id = uuid4()
    service = build_service()
    order_repo = FakeOrderRepository()
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=organization_id)}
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
            customer_id=customer_id,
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
async def test_create_invoice_rejects_order_with_no_remaining_invoiceable_items() -> None:
    organization_id = uuid4()
    order_id = uuid4()
    service = build_service()
    invoice_repo = FakeInvoiceRepository()
    service._order_repo = FakeOrderRepository(
        SimpleNamespace(
            id=order_id,
            organization_id=organization_id,
            customer_id=uuid4(),
            status=SalesOrderStatus.CONFIRMED,
            items=[FakeOrderItem()],
        )
    )
    service._invoice_repo = invoice_repo

    with pytest.raises(ValidationError):
        await service.create_invoice_from_order(order_id=order_id, organization_id=organization_id)

    assert invoice_repo.created is False
