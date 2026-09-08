from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.catalog import models as catalog_models  # noqa: F401
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.inventory.models import StockBalance, StockReservation
from app.modules.inventory.service import InventoryService
from app.modules.organization import models as organization_models  # noqa: F401


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeWarehouseRepository:
    def __init__(self, warehouses: dict[UUID, SimpleNamespace]) -> None:
        self.warehouses = warehouses

    async def get_by_id_and_org(self, warehouse_id: UUID, organization_id: UUID):
        warehouse = self.warehouses.get(warehouse_id)
        if warehouse and warehouse.organization_id == organization_id:
            return warehouse
        return None


class FakeProductRepository:
    def __init__(self, products: dict[UUID, SimpleNamespace]) -> None:
        self.products = products

    async def get_by_id(self, product_id: UUID, organization_id: UUID | None = None):
        product = self.products.get(product_id)
        if product and organization_id and product.organization_id != organization_id:
            return None
        return product


class FakeVariantRepository:
    def __init__(self, variants: dict[UUID, SimpleNamespace]) -> None:
        self.variants = variants

    async def get_by_id(self, variant_id: UUID, organization_id: UUID | None = None):
        variant = self.variants.get(variant_id)
        if variant and organization_id and variant.organization_id != organization_id:
            return None
        return variant


class FakeBalanceRepository:
    def __init__(self, balance: StockBalance) -> None:
        self.balance = balance

    async def get_or_create(self, **kwargs):
        return self.balance

    async def get_by_warehouse_product(self, **kwargs):
        if (
            kwargs["warehouse_id"] == self.balance.warehouse_id
            and kwargs["product_id"] == self.balance.product_id
            and kwargs.get("variant_id") == self.balance.variant_id
            and kwargs.get("organization_id") == self.balance.organization_id
        ):
            return self.balance
        return None


class FakeReservationRepository:
    def __init__(self, reservation: StockReservation | None = None) -> None:
        self.reservation = reservation
        self.created_kwargs: dict | None = None

    async def create(self, **kwargs):
        self.created_kwargs = kwargs
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_id_or_raise(self, reservation_id: UUID, organization_id: UUID | None = None):
        if (
            self.reservation is None
            or self.reservation.id != reservation_id
            or (organization_id and self.reservation.organization_id != organization_id)
        ):
            raise ResourceNotFoundError("StockReservation", str(reservation_id))
        return self.reservation


def build_service(
    organization_id: UUID,
    warehouse_id: UUID,
    product_id: UUID,
    *,
    variant: SimpleNamespace | None = None,
    balance: StockBalance | None = None,
) -> InventoryService:
    service = InventoryService(FakeSession())  # type: ignore[arg-type]
    service._warehouse_repo = FakeWarehouseRepository(
        {
            warehouse_id: SimpleNamespace(
                id=warehouse_id,
                organization_id=organization_id,
                is_active=True,
            )
        }
    )
    service._product_repo = FakeProductRepository(
        {product_id: SimpleNamespace(id=product_id, organization_id=organization_id)}
    )
    service._variant_repo = FakeVariantRepository(
        {variant.id: variant} if variant is not None else {}
    )
    if balance is not None:
        service._balance_repo = FakeBalanceRepository(balance)
    return service


def test_stock_balance_removal_respects_reserved_stock() -> None:
    balance = StockBalance.create(
        organization_id=uuid4(),
        warehouse_id=uuid4(),
        product_id=uuid4(),
        quantity_on_hand=10,
        quantity_reserved=8,
    )

    with pytest.raises(ValueError, match="Insufficient available stock"):
        balance.remove_stock(3)

    balance.remove_stock(2)

    assert balance.quantity_on_hand == 8
    assert balance.quantity_reserved == 8
    assert balance.quantity_available == 0


def test_stock_balance_rejects_invalid_initial_quantities() -> None:
    with pytest.raises(ValueError, match="Reserved quantity"):
        StockBalance.create(
            organization_id=uuid4(),
            warehouse_id=uuid4(),
            product_id=uuid4(),
            quantity_on_hand=1,
            quantity_reserved=2,
        )


@pytest.mark.asyncio
async def test_adjust_stock_rejects_variant_for_different_product() -> None:
    organization_id = uuid4()
    warehouse_id = uuid4()
    product_id = uuid4()
    variant_id = uuid4()
    service = build_service(
        organization_id,
        warehouse_id,
        product_id,
        variant=SimpleNamespace(
            id=variant_id,
            organization_id=organization_id,
            product_id=uuid4(),
        ),
    )

    with pytest.raises(ValidationError, match="Variant"):
        await service.adjust_stock(
            organization_id=organization_id,
            actor_id=uuid4(),
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id,
            quantity=1,
            reason="test",
        )


@pytest.mark.asyncio
async def test_create_reservation_maps_metadata_to_orm_attribute() -> None:
    organization_id = uuid4()
    warehouse_id = uuid4()
    product_id = uuid4()
    balance = StockBalance.create(
        organization_id=organization_id,
        warehouse_id=warehouse_id,
        product_id=product_id,
        quantity_on_hand=5,
    )
    service = build_service(organization_id, warehouse_id, product_id, balance=balance)
    reservation_repo = FakeReservationRepository()
    service._reservation_repo = reservation_repo

    await service.create_reservation(
        organization_id=organization_id,
        actor_id=uuid4(),
        warehouse_id=warehouse_id,
        product_id=product_id,
        reference_type="sales_order",
        reference_id=uuid4(),
        quantity=2,
        metadata={"source": "test"},
    )

    assert reservation_repo.created_kwargs is not None
    assert reservation_repo.created_kwargs["metadata_"] == {"source": "test"}
    assert "metadata" not in reservation_repo.created_kwargs


@pytest.mark.asyncio
async def test_fulfill_reservation_consumes_reserved_stock() -> None:
    organization_id = uuid4()
    warehouse_id = uuid4()
    product_id = uuid4()
    reservation = StockReservation.create(
        organization_id=organization_id,
        warehouse_id=warehouse_id,
        product_id=product_id,
        reference_type="sales_order",
        reference_id=uuid4(),
        quantity=5,
    )
    reservation.id = uuid4()
    balance = StockBalance.create(
        organization_id=organization_id,
        warehouse_id=warehouse_id,
        product_id=product_id,
        quantity_on_hand=10,
        quantity_reserved=5,
    )
    service = build_service(organization_id, warehouse_id, product_id, balance=balance)
    service._reservation_repo = FakeReservationRepository(reservation)

    await service.fulfill_reservation(
        organization_id=organization_id,
        reservation_id=reservation.id,
        actor_id=uuid4(),
        quantity=3,
    )

    assert reservation.quantity_fulfilled == 3
    assert reservation.status == "partially_fulfilled"
    assert balance.quantity_on_hand == 7
    assert balance.quantity_reserved == 2
    assert balance.quantity_available == 5


@pytest.mark.asyncio
async def test_fulfill_reservation_is_tenant_scoped() -> None:
    organization_id = uuid4()
    warehouse_id = uuid4()
    product_id = uuid4()
    reservation = StockReservation.create(
        organization_id=uuid4(),
        warehouse_id=warehouse_id,
        product_id=product_id,
        reference_type="sales_order",
        reference_id=uuid4(),
        quantity=1,
    )
    reservation.id = uuid4()
    balance = StockBalance.create(
        organization_id=organization_id,
        warehouse_id=warehouse_id,
        product_id=product_id,
        quantity_on_hand=1,
        quantity_reserved=1,
    )
    service = build_service(organization_id, warehouse_id, product_id, balance=balance)
    service._reservation_repo = FakeReservationRepository(reservation)

    with pytest.raises(ResourceNotFoundError):
        await service.fulfill_reservation(
            organization_id=organization_id,
            reservation_id=reservation.id,
            actor_id=uuid4(),
            quantity=1,
        )
