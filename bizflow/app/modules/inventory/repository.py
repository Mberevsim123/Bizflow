"""Inventory module repository layer.

Provides data access operations for inventory entities with optimized queries.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, bindparam, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import StockReservationStatus
from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountItem,
    InventoryMovement,
    LowStockAlert,
    StockBalance,
    StockReservation,
    StockTransfer,
)
from app.modules.catalog.models import Product

logger = get_logger(__name__)


class StockBalanceRepository:
    """Repository for StockBalance database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def get_by_id(
        self,
        balance_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[StockBalance]:
        """Get a stock balance by ID."""
        stmt = select(StockBalance).where(StockBalance.id == balance_id)
        if organization_id:
            stmt = stmt.where(StockBalance.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        balance_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> StockBalance:
        """Get a stock balance by ID or raise ResourceNotFoundError."""
        balance = await self.get_by_id(balance_id, organization_id)
        if balance is None:
            raise ResourceNotFoundError("StockBalance", str(balance_id))
        return balance

    async def get_by_ids(
        self,
        balance_ids: list[UUID],
        organization_id: Optional[UUID] = None,
    ) -> list[StockBalance]:
        """Get multiple stock balances by ID in a single query."""
        if not balance_ids:
            return []
        stmt = select(StockBalance).where(StockBalance.id.in_(balance_ids))
        if organization_id:
            stmt = stmt.where(StockBalance.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_warehouse_product(
        self,
        warehouse_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        for_update: bool = False,
    ) -> Optional[StockBalance]:
        """Get stock balance for a specific product/variant at a warehouse."""
        stmt = select(StockBalance).where(
            StockBalance.warehouse_id == warehouse_id,
            StockBalance.product_id == product_id,
            StockBalance.variant_id == variant_id,
        )
        if organization_id:
            stmt = stmt.where(StockBalance.organization_id == organization_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        organization_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
    ) -> StockBalance:
        """Get existing balance or create a new one."""
        balance = await self.get_by_warehouse_product(
            warehouse_id,
            product_id,
            variant_id,
            organization_id=organization_id,
            for_update=True,
        )
        if balance is None:
            balance = StockBalance.create(
                organization_id=organization_id,
                warehouse_id=warehouse_id,
                product_id=product_id,
                variant_id=variant_id,
            )
            self._session.add(balance)
            await self._session.flush()
            logger.info(
                "stock_balance_created",
                warehouse_id=str(warehouse_id),
                product_id=str(product_id),
            )
        return balance

    async def get_by_warehouse(
        self,
        warehouse_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 100,
        offset: int = 0,
        product_id: Optional[UUID] = None,
        min_quantity: Optional[int] = None,
        max_quantity: Optional[int] = None,
    ) -> Tuple[list[StockBalance], int]:
        """Get all stock balances for a warehouse with pagination."""
        conditions = [StockBalance.warehouse_id == warehouse_id]

        if organization_id:
            conditions.append(StockBalance.organization_id == organization_id)
        if product_id:
            conditions.append(StockBalance.product_id == product_id)
        if min_quantity is not None:
            conditions.append(StockBalance.quantity_on_hand >= min_quantity)
        if max_quantity is not None:
            conditions.append(StockBalance.quantity_on_hand <= max_quantity)

        count_stmt = select(func.count()).select_from(StockBalance).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(StockBalance)
            .where(and_(*conditions))
            .options(
                selectinload(StockBalance.product),
                selectinload(StockBalance.variant),
            )
            .offset(offset)
            .limit(limit)
            .order_by(StockBalance.product_id)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        warehouse_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
        search: Optional[str] = None,
        low_stock_only: bool = False,
    ) -> Tuple[list[StockBalance], int]:
        """Get stock balances for an organization with filters."""
        conditions = [StockBalance.organization_id == organization_id]

        if warehouse_id:
            conditions.append(StockBalance.warehouse_id == warehouse_id)
        if product_id:
            conditions.append(StockBalance.product_id == product_id)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Product.name.ilike(search_term),
                    Product.sku.ilike(search_term),
                    Product.barcode.ilike(search_term),
                )
            )
        if low_stock_only:
            conditions.append(
                StockBalance.quantity_available <= StockBalance.reorder_point
            )
            conditions.append(StockBalance.reorder_point.is_not(None))

        count_stmt = select(func.count()).select_from(StockBalance)
        if search:
            count_stmt = count_stmt.join(Product, Product.id == StockBalance.product_id)
        count_stmt = count_stmt.where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = select(StockBalance)
        if search:
            stmt = stmt.join(Product, Product.id == StockBalance.product_id)
        stmt = (
            stmt.where(and_(*conditions))
            .options(
                selectinload(StockBalance.warehouse),
                selectinload(StockBalance.product),
                selectinload(StockBalance.variant),
            )
            .offset(offset)
            .limit(limit)
            .order_by(StockBalance.quantity_available)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, balance: StockBalance, **kwargs: Any) -> StockBalance:
        """Update a stock balance."""
        for key, value in kwargs.items():
            if hasattr(balance, key):
                setattr(balance, key, value)
        balance.update_quantities()
        await self._session.flush()
        return balance

    async def add_stock(
        self,
        balance: StockBalance,
        quantity: int,
    ) -> StockBalance:
        """Add stock to a balance."""
        balance.add_stock(quantity)
        await self._session.flush()
        return balance

    async def remove_stock(
        self,
        balance: StockBalance,
        quantity: int,
    ) -> StockBalance:
        """Remove stock from a balance."""
        balance.remove_stock(quantity)
        await self._session.flush()
        return balance

    async def reserve_stock(
        self,
        balance: StockBalance,
        quantity: int,
    ) -> StockBalance:
        """Reserve stock on a balance."""
        balance.reserve_stock(quantity)
        await self._session.flush()
        return balance

    async def release_reservation(
        self,
        balance: StockBalance,
        quantity: int,
    ) -> StockBalance:
        """Release reserved stock."""
        balance.release_reservation(quantity)
        await self._session.flush()
        return balance

    async def bulk_update_quantities(
        self,
        updates: list[dict[str, Any]],
    ) -> int:
        """Bulk-update stock quantities for many balances in two round trips.

        Each dict in `updates` must contain "id" and may contain any of
        "quantity_on_hand", "quantity_reserved", "quantity_ordered". Any
        field omitted for a given row keeps that balance's current value.
        `quantity_available` is always recalculated server-side from the
        resulting on_hand/reserved values, matching
        `StockBalance.update_quantities()`.

        Unlike a naive per-row get+set+flush loop (N SELECTs + N implicit
        UPDATEs via the unit of work), this issues exactly one SELECT to
        load every referenced balance and one executemany-style UPDATE to
        write them all back, regardless of how many rows are in `updates`.

        Returns the number of balances actually updated (rows in
        `updates` referencing an unknown id are skipped and not counted).
        """
        if not updates:
            return 0

        ids = [u["id"] for u in updates]
        existing = {b.id: b for b in await self.get_by_ids(ids)}

        params: list[dict[str, Any]] = []
        for update_data in updates:
            balance = existing.get(update_data["id"])
            if balance is None:
                logger.warning(
                    "bulk_update_quantities_skipped_unknown_id",
                    balance_id=str(update_data["id"]),
                )
                continue

            quantity_on_hand = update_data.get(
                "quantity_on_hand", balance.quantity_on_hand
            )
            quantity_reserved = update_data.get(
                "quantity_reserved", balance.quantity_reserved
            )
            quantity_ordered = update_data.get(
                "quantity_ordered", balance.quantity_ordered
            )

            params.append(
                {
                    "b_id": balance.id,
                    "quantity_on_hand": quantity_on_hand,
                    "quantity_reserved": quantity_reserved,
                    "quantity_ordered": quantity_ordered,
                    "quantity_available": quantity_on_hand - quantity_reserved,
                }
            )

        if not params:
            return 0

        stmt = (
            update(StockBalance)
            .where(StockBalance.id == bindparam("b_id"))
            .values(
                quantity_on_hand=bindparam("quantity_on_hand"),
                quantity_reserved=bindparam("quantity_reserved"),
                quantity_ordered=bindparam("quantity_ordered"),
                quantity_available=bindparam("quantity_available"),
            )
        )
        await self._session.execute(stmt, params)

        # The Core UPDATE above bypasses the ORM's normal attribute-set
        # path, so any StockBalance objects already loaded into this
        # session's identity map (e.g. the ones in `existing`) now hold
        # stale in-memory values. Expire them so the next access
        # transparently re-reads the row we just wrote.
        for balance in existing.values():
            self._session.expire(balance)

        await self._session.flush()

        logger.info(
            "stock_balances_bulk_updated",
            count=len(params),
        )
        return len(params)


class InventoryMovementRepository:
    """Repository for InventoryMovement database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> InventoryMovement:
        """Create a new inventory movement."""
        movement = InventoryMovement.create(**kwargs)
        self._session.add(movement)
        await self._session.flush()
        logger.info("inventory_movement_created", movement_id=str(movement.id))
        return movement

    async def bulk_create(
        self,
        movements: list[dict[str, Any]],
    ) -> list[InventoryMovement]:
        """Create many inventory movements in a single flush.

        Prefer this over calling `create()` in a loop when writing a
        batch (e.g. importing a purchase order with many lines) — it
        still issues one INSERT per row (movements carry generated
        server-side defaults and relationships that make a pure Core
        `executemany` awkward here), but defers the flush until every
        object has been added, cutting round trips from N to 1.
        """
        if not movements:
            return []

        created = [InventoryMovement.create(**kwargs) for kwargs in movements]
        self._session.add_all(created)
        await self._session.flush()
        logger.info("inventory_movements_bulk_created", count=len(created))
        return created

    async def get_by_id(
        self,
        movement_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[InventoryMovement]:
        """Get an inventory movement by ID."""
        stmt = select(InventoryMovement).where(InventoryMovement.id == movement_id)
        if organization_id:
            stmt = stmt.where(InventoryMovement.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        movement_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> InventoryMovement:
        """Get a movement by ID or raise ResourceNotFoundError."""
        movement = await self.get_by_id(movement_id, organization_id)
        if movement is None:
            raise ResourceNotFoundError("InventoryMovement", str(movement_id))
        return movement

    async def get_by_reference(
        self,
        reference_type: str,
        reference_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[InventoryMovement]:
        """Get movements by reference."""
        stmt = select(InventoryMovement).where(
            InventoryMovement.reference_type == reference_type,
            InventoryMovement.reference_id == reference_id,
        ).order_by(InventoryMovement.created_at.desc())
        if organization_id:
            stmt = stmt.where(InventoryMovement.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        movement_type: Optional[str] = None,
        status: Optional[str] = None,
        warehouse_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[InventoryMovement], int]:
        """Get movements for an organization with filters."""
        conditions = [InventoryMovement.organization_id == organization_id]

        if movement_type:
            conditions.append(InventoryMovement.movement_type == movement_type)
        if status:
            conditions.append(InventoryMovement.status == status)
        if warehouse_id:
            conditions.append(InventoryMovement.warehouse_id == warehouse_id)
        if start_date:
            conditions.append(InventoryMovement.movement_date >= start_date)
        if end_date:
            conditions.append(InventoryMovement.movement_date <= end_date)

        count_stmt = select(func.count()).select_from(InventoryMovement).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(InventoryMovement)
            .where(and_(*conditions))
            .options(
                selectinload(InventoryMovement.items),
                selectinload(InventoryMovement.warehouse),
            )
            .offset(offset)
            .limit(limit)
            .order_by(InventoryMovement.movement_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, movement: InventoryMovement, **kwargs: Any) -> InventoryMovement:
        """Update an inventory movement."""
        for key, value in kwargs.items():
            if hasattr(movement, key):
                setattr(movement, key, value)
        await self._session.flush()
        return movement


class StockReservationRepository:
    """Repository for StockReservation database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> StockReservation:
        """Create a new stock reservation."""
        reservation = StockReservation.create(**kwargs)
        self._session.add(reservation)
        await self._session.flush()
        logger.info("stock_reservation_created", reservation_id=str(reservation.id))
        return reservation

    async def get_by_id(
        self,
        reservation_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[StockReservation]:
        """Get a reservation by ID."""
        stmt = select(StockReservation).where(StockReservation.id == reservation_id)
        if organization_id:
            stmt = stmt.where(StockReservation.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        reservation_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> StockReservation:
        """Get a reservation by ID or raise ResourceNotFoundError."""
        reservation = await self.get_by_id(reservation_id, organization_id)
        if reservation is None:
            raise ResourceNotFoundError("StockReservation", str(reservation_id))
        return reservation

    async def get_by_reference(
        self,
        reference_type: str,
        reference_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[StockReservation]:
        """Get reservations by reference."""
        stmt = select(StockReservation).where(
            StockReservation.reference_type == reference_type,
            StockReservation.reference_id == reference_id,
        )
        if organization_id:
            stmt = stmt.where(StockReservation.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_all(
        self,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
        status: Optional[str] = None,
        warehouse_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
    ) -> Tuple[list[StockReservation], int]:
        """Get reservations with filters and pagination."""
        filters = [StockReservation.organization_id == organization_id]
        if status:
            filters.append(StockReservation.status == status)
        if warehouse_id:
            filters.append(StockReservation.warehouse_id == warehouse_id)
        if product_id:
            filters.append(StockReservation.product_id == product_id)

        stmt = (
            select(StockReservation)
            .options(
                selectinload(StockReservation.warehouse),
                selectinload(StockReservation.product),
                selectinload(StockReservation.variant),
            )
            .where(and_(*filters))
            .order_by(StockReservation.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        count_stmt = select(func.count()).select_from(StockReservation).where(and_(*filters))

        result = await self._session.execute(stmt)
        total_result = await self._session.execute(count_stmt)
        return list(result.scalars().all()), total_result.scalar_one()

    async def get_active_by_warehouse_product(
        self,
        warehouse_id: UUID,
        product_id: UUID,
        variant_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
    ) -> list[StockReservation]:
        """Get active reservations for a product at a warehouse."""
        stmt = select(StockReservation).where(
            StockReservation.warehouse_id == warehouse_id,
            StockReservation.product_id == product_id,
            StockReservation.variant_id == variant_id,
            StockReservation.status.in_([
                StockReservationStatus.PENDING,
                StockReservationStatus.CONFIRMED,
                StockReservationStatus.PARTIALLY_FULFILLED,
            ]),
            StockReservation.quantity > StockReservation.quantity_fulfilled,
        )
        if organization_id:
            stmt = stmt.where(StockReservation.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, reservation: StockReservation, **kwargs: Any) -> StockReservation:
        """Update a reservation."""
        for key, value in kwargs.items():
            if hasattr(reservation, key):
                setattr(reservation, key, value)
        await self._session.flush()
        return reservation

    async def expire_expired(self) -> int:
        """Mark expired reservations as expired.

        Already a genuine bulk operation: a single UPDATE...WHERE
        statement affecting every qualifying row, with no per-row
        Python loop or extra round trips.
        """
        now = utc_now()
        stmt = (
            update(StockReservation)
            .where(
                StockReservation.expires_at < now,
                StockReservation.status.in_([
                    StockReservationStatus.PENDING,
                    StockReservationStatus.CONFIRMED,
                ]),
            )
            .values(status=StockReservationStatus.EXPIRED)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount


class StockTransferRepository:
    """Repository for StockTransfer database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> StockTransfer:
        """Create a new stock transfer."""
        transfer = StockTransfer.create(**kwargs)
        self._session.add(transfer)
        await self._session.flush()
        logger.info("stock_transfer_created", transfer_id=str(transfer.id))
        return transfer

    async def get_by_id(
        self,
        transfer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[StockTransfer]:
        """Get a transfer by ID."""
        stmt = select(StockTransfer).where(StockTransfer.id == transfer_id)
        if organization_id:
            stmt = stmt.where(StockTransfer.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        transfer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> StockTransfer:
        """Get a transfer by ID or raise ResourceNotFoundError."""
        transfer = await self.get_by_id(transfer_id, organization_id)
        if transfer is None:
            raise ResourceNotFoundError("StockTransfer", str(transfer_id))
        return transfer

    async def get_by_number(
        self,
        transfer_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[StockTransfer]:
        """Get a transfer by number."""
        stmt = select(StockTransfer).where(StockTransfer.transfer_number == transfer_number)
        if organization_id:
            stmt = stmt.where(StockTransfer.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[str] = None,
        source_warehouse_id: Optional[UUID] = None,
        destination_warehouse_id: Optional[UUID] = None,
    ) -> Tuple[list[StockTransfer], int]:
        """Get transfers for an organization with filters."""
        conditions = [StockTransfer.organization_id == organization_id]

        if status:
            conditions.append(StockTransfer.status == status)
        if source_warehouse_id:
            conditions.append(StockTransfer.source_warehouse_id == source_warehouse_id)
        if destination_warehouse_id:
            conditions.append(
                StockTransfer.destination_warehouse_id == destination_warehouse_id
            )

        count_stmt = select(func.count()).select_from(StockTransfer).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(StockTransfer)
            .where(and_(*conditions))
            .options(
                selectinload(StockTransfer.items),
                selectinload(StockTransfer.source_warehouse),
                selectinload(StockTransfer.destination_warehouse),
            )
            .offset(offset)
            .limit(limit)
            .order_by(StockTransfer.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, transfer: StockTransfer, **kwargs: Any) -> StockTransfer:
        """Update a transfer."""
        for key, value in kwargs.items():
            if hasattr(transfer, key):
                setattr(transfer, key, value)
        await self._session.flush()
        return transfer


class InventoryCountRepository:
    """Repository for InventoryCount database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> InventoryCount:
        """Create a new inventory count."""
        count = InventoryCount.create(**kwargs)
        self._session.add(count)
        await self._session.flush()
        logger.info("inventory_count_created", count_id=str(count.id))
        return count

    async def get_by_id(
        self,
        count_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[InventoryCount]:
        """Get a count by ID."""
        stmt = select(InventoryCount).where(InventoryCount.id == count_id)
        if organization_id:
            stmt = stmt.where(InventoryCount.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        count_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> InventoryCount:
        """Get a count by ID or raise ResourceNotFoundError."""
        count = await self.get_by_id(count_id, organization_id)
        if count is None:
            raise ResourceNotFoundError("InventoryCount", str(count_id))
        return count

    async def get_by_number(
        self,
        count_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[InventoryCount]:
        """Get a count by number."""
        stmt = select(InventoryCount).where(InventoryCount.count_number == count_number)
        if organization_id:
            stmt = stmt.where(InventoryCount.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[str] = None,
        warehouse_id: Optional[UUID] = None,
    ) -> Tuple[list[InventoryCount], int]:
        """Get counts for an organization with filters."""
        conditions = [InventoryCount.organization_id == organization_id]

        if status:
            conditions.append(InventoryCount.status == status)
        if warehouse_id:
            conditions.append(InventoryCount.warehouse_id == warehouse_id)

        count_stmt = select(func.count()).select_from(InventoryCount).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(InventoryCount)
            .where(and_(*conditions))
            .options(
                selectinload(InventoryCount.items),
                selectinload(InventoryCount.warehouse),
            )
            .offset(offset)
            .limit(limit)
            .order_by(InventoryCount.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, count: InventoryCount, **kwargs: Any) -> InventoryCount:
        """Update a count."""
        for key, value in kwargs.items():
            if hasattr(count, key):
                setattr(count, key, value)
        await self._session.flush()
        return count

    async def bulk_upsert_items(
        self,
        count_id: UUID,
        items: list[dict[str, Any]],
    ) -> list[InventoryCountItem]:
        """Create or update many count-item rows for one count in minimal round trips.

        Each dict must contain "product_id" and may contain "variant_id"
        plus any InventoryCountItem field (e.g. "system_quantity",
        "counted_quantity"). Matches the existing row by
        (count_id, product_id, variant_id) — the same tuple the model's
        `uq_count_items_product_variant` unique constraint enforces.

        Issues one SELECT to find which rows already exist, then adds
        every new row in a single `add_all` and applies in-place updates
        to existing rows, deferring the flush until the end so all
        changes commit in one round trip.
        """
        if not items:
            return []

        stmt = select(InventoryCountItem).where(InventoryCountItem.count_id == count_id)
        result = await self._session.execute(stmt)
        existing_by_key = {
            (row.product_id, row.variant_id): row for row in result.scalars().all()
        }

        to_create: list[InventoryCountItem] = []
        touched: list[InventoryCountItem] = []

        for item in items:
            key = (item["product_id"], item.get("variant_id"))
            existing = existing_by_key.get(key)

            if existing is not None:
                for field, value in item.items():
                    if field in ("product_id", "variant_id"):
                        continue
                    if hasattr(existing, field):
                        setattr(existing, field, value)
                touched.append(existing)
            else:
                to_create.append(InventoryCountItem.create(count_id=count_id, **item))

        if to_create:
            self._session.add_all(to_create)

        await self._session.flush()

        logger.info(
            "inventory_count_items_bulk_upserted",
            count_id=str(count_id),
            created=len(to_create),
            updated=len(touched),
        )
        return to_create + touched


class LowStockAlertRepository:
    """Repository for LowStockAlert database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> LowStockAlert:
        """Create a new low stock alert."""
        alert = LowStockAlert.create(**kwargs)
        self._session.add(alert)
        await self._session.flush()
        logger.info("low_stock_alert_created", alert_id=str(alert.id))
        return alert

    async def get_by_id(
        self,
        alert_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[LowStockAlert]:
        """Get an alert by ID."""
        stmt = select(LowStockAlert).where(LowStockAlert.id == alert_id)
        if organization_id:
            stmt = stmt.where(LowStockAlert.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_unresolved(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[LowStockAlert], int]:
        """Get unresolved alerts for an organization."""
        conditions = [
            LowStockAlert.organization_id == organization_id,
            LowStockAlert.is_resolved.is_(False),
        ]

        count_stmt = select(func.count()).select_from(LowStockAlert).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(LowStockAlert)
            .where(and_(*conditions))
            .options(
                selectinload(LowStockAlert.product),
                selectinload(LowStockAlert.variant),
                selectinload(LowStockAlert.warehouse),
            )
            .offset(offset)
            .limit(limit)
            .order_by(LowStockAlert.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        unresolved_only: bool = False,
    ) -> Tuple[list[LowStockAlert], int]:
        """Get alerts for an organization with pagination."""
        conditions = [LowStockAlert.organization_id == organization_id]
        if unresolved_only:
            conditions.append(LowStockAlert.is_resolved.is_(False))

        count_stmt = select(func.count()).select_from(LowStockAlert).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(LowStockAlert)
            .where(and_(*conditions))
            .options(
                selectinload(LowStockAlert.product),
                selectinload(LowStockAlert.variant),
                selectinload(LowStockAlert.warehouse),
            )
            .offset(offset)
            .limit(limit)
            .order_by(LowStockAlert.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def resolve(
        self,
        alert_id: UUID,
        resolved_by: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[LowStockAlert]:
        """Resolve an alert."""
        alert = await self.get_by_id(alert_id, organization_id)
        if alert:
            alert.resolve(resolved_by)
            await self._session.flush()
        return alert

    async def bulk_resolve(
        self,
        alert_ids: list[UUID],
        resolved_by: UUID,
        organization_id: Optional[UUID] = None,
    ) -> int:
        """Resolve many alerts in a single UPDATE statement.

        Prefer this over calling `resolve()` in a loop when clearing a
        batch of alerts (e.g. after a stock replenishment run) — one
        round trip regardless of how many ids are passed in.
        """
        if not alert_ids:
            return 0

        stmt = (
            update(LowStockAlert)
            .where(
                LowStockAlert.id.in_(alert_ids),
                LowStockAlert.is_resolved.is_(False),
            )
            .values(
                is_resolved=True,
                resolved_at=utc_now(),
                resolved_by=resolved_by,
            )
        )
        if organization_id:
            stmt = stmt.where(LowStockAlert.organization_id == organization_id)
        result = await self._session.execute(stmt)
        await self._session.flush()

        logger.info(
            "low_stock_alerts_bulk_resolved",
            count=result.rowcount,
            resolved_by=str(resolved_by),
        )
        return result.rowcount

    async def update(self, alert: LowStockAlert, **kwargs: Any) -> LowStockAlert:
        """Update an alert."""
        for key, value in kwargs.items():
            if hasattr(alert, key):
                setattr(alert, key, value)
        await self._session.flush()
        return alert
