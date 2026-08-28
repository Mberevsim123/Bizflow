"""Inventory module business logic layer.

Implements inventory operations with proper transaction management,
tenant isolation, and concurrency control.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    InventoryMovementType,
    InventoryMovementStatus,
    StockReservationStatus,
    StockTransferStatus,
    InventoryCountStatus,
)
from app.core.exceptions import (
    ResourceNotFoundError,
    ValidationError,
    InsufficientInventoryError,
)
from app.core.logging import get_logger
from app.modules.catalog.repository import ProductRepository, ProductVariantRepository
from app.modules.inventory.models import (
    StockBalance,
    InventoryMovement,
    InventoryMovementItem,
    StockReservation,
    StockTransfer,
    StockTransferItem,
    InventoryCount,
    InventoryCountItem,
    LowStockAlert,
)
from app.modules.inventory.repository import (
    StockBalanceRepository,
    InventoryMovementRepository,
    StockReservationRepository,
    StockTransferRepository,
    InventoryCountRepository,
    LowStockAlertRepository,
)
from app.modules.organization.repository import WarehouseRepository

logger = get_logger(__name__)


class InventoryService:
    """Inventory service with transaction management and domain validation."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize inventory service."""
        self._session = session
        self._balance_repo = StockBalanceRepository(session)
        self._movement_repo = InventoryMovementRepository(session)
        self._reservation_repo = StockReservationRepository(session)
        self._transfer_repo = StockTransferRepository(session)
        self._count_repo = InventoryCountRepository(session)
        self._alert_repo = LowStockAlertRepository(session)
        self._product_repo = ProductRepository(session)
        self._variant_repo = ProductVariantRepository(session)
        self._warehouse_repo = WarehouseRepository(session)

    # ===== Domain Integrity Validations =====

    async def _validate_warehouse(
        self,
        organization_id: UUID,
        warehouse_id: UUID,
    ) -> None:
        """Validate warehouse exists, belongs to the organization, and is active."""
        warehouse = await self._warehouse_repo.get_by_id(warehouse_id)
        if warehouse is None:
            raise ResourceNotFoundError("Warehouse", str(warehouse_id))
        if warehouse.organization_id != organization_id:
            raise ValidationError("Warehouse does not belong to the organization")
        if not warehouse.is_active:
            raise ValidationError("Warehouse is not active")

    async def _validate_product(
        self,
        organization_id: UUID,
        product_id: UUID,
    ) -> None:
        """Validate product exists and belongs to the organization."""
        product = await self._product_repo.get_by_id(product_id)
        if product is None:
            raise ResourceNotFoundError("Product", str(product_id))
        if product.organization_id != organization_id:
            raise ValidationError("Product does not belong to the organization")

    # ===== Stock Balance Operations =====

    async def get_stock_balance(
        self,
        balance_id: UUID,
    ) -> StockBalance:
        """Get a stock balance by ID."""
        return await self._balance_repo.get_by_id_or_raise(balance_id)

    async def get_stock_balances(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        warehouse_id: Optional[UUID] = None,
        product_id: Optional[UUID] = None,
        low_stock_only: bool = False,
    ) -> Tuple[list[StockBalance], int]:
        """Get stock balances with filters."""
        if warehouse_id:
            await self._validate_warehouse(organization_id, warehouse_id)
            balances, total = await self._balance_repo.get_by_warehouse(
                warehouse_id=warehouse_id,
                limit=limit,
                offset=offset,
            )
        else:
            balances, total = await self._balance_repo.get_by_organization(
                organization_id=organization_id,
                limit=limit,
                offset=offset,
                product_id=product_id,
                low_stock_only=low_stock_only,
            )

        return balances, total

    async def adjust_stock(
        self,
        organization_id: UUID,
        actor_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        quantity: int,
        reason: str,
        variant_id: Optional[UUID] = None,
        reference_type: Optional[str] = None,
        reference_id: Optional[UUID] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> tuple[StockBalance, InventoryMovement]:
        """Adjust stock quantity (positive for increase, negative for decrease)."""
        await self._validate_warehouse(organization_id, warehouse_id)
        await self._validate_product(organization_id, product_id)

        # Get or create stock balance
        balance = await self._balance_repo.get_or_create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id,
        )

        # Get current quantities before adjustment
        before_quantity = balance.quantity_on_hand

        # Apply adjustment
        if quantity > 0:
            balance.add_stock(quantity)
            movement_type = InventoryMovementType.INBOUND
        elif quantity < 0:
            try:
                balance.remove_stock(abs(quantity))
            except ValueError as e:
                raise InsufficientInventoryError(str(e))
            movement_type = InventoryMovementType.OUTBOUND
        else:
            raise ValidationError("Adjustment quantity must be non-zero")

        # Create movement record
        movement = await self._movement_repo.create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            movement_type=movement_type,
            created_by=actor_id,
            description=reason,
            reference_type=reference_type,
            reference_id=reference_id,
            status=InventoryMovementStatus.COMPLETED,
            metadata=metadata,
        )

        # Create movement item
        movement_item = InventoryMovementItem.create(
            movement_id=movement.id,
            product_id=product_id,
            variant_id=variant_id,
            quantity=abs(quantity),
            quantity_before=before_quantity,
            quantity_after=balance.quantity_on_hand,
        )
        self._session.add(movement_item)
        await self._session.flush()

        # Check for low stock alerts
        await self._check_low_stock_alert(balance)

        logger.info(
            "stock_adjusted",
            actor_id=str(actor_id),
            warehouse_id=str(warehouse_id),
            product_id=str(product_id),
            quantity=quantity,
            balance_id=str(balance.id),
        )

        return balance, movement

    async def _check_low_stock_alert(self, balance: StockBalance) -> None:
        """Check if stock is low and create alert if needed."""
        if balance.is_low_stock():
            # Check if there's already an unresolved alert
            alerts, _ = await self._alert_repo.get_unresolved(
                organization_id=balance.organization_id,
                limit=1,
            )
            existing = any(
                a.warehouse_id == balance.warehouse_id
                and a.product_id == balance.product_id
                and a.variant_id == balance.variant_id
                for a in alerts
            )

            if not existing:
                await self._alert_repo.create(
                    organization_id=balance.organization_id,
                    warehouse_id=balance.warehouse_id,
                    product_id=balance.product_id,
                    variant_id=balance.variant_id,
                    current_quantity=balance.quantity_available,
                    threshold_quantity=balance.reorder_point or 0,
                    alert_type="low_stock",
                    message=f"Stock below reorder point: {balance.quantity_available} available",
                )

        if balance.is_out_of_stock():
            # Check if there's already an unresolved alert
            alerts, _ = await self._alert_repo.get_unresolved(
                organization_id=balance.organization_id,
                limit=1,
            )
            existing = any(
                a.warehouse_id == balance.warehouse_id
                and a.product_id == balance.product_id
                and a.variant_id == balance.variant_id
                for a in alerts
            )

            if not existing:
                await self._alert_repo.create(
                    organization_id=balance.organization_id,
                    warehouse_id=balance.warehouse_id,
                    product_id=balance.product_id,
                    variant_id=balance.variant_id,
                    current_quantity=0,
                    threshold_quantity=1,
                    alert_type="out_of_stock",
                    message="Product is out of stock",
                )

    # ===== Inventory Movement Operations =====

    async def create_movement(
        self,
        organization_id: UUID,
        actor_id: UUID,
        warehouse_id: UUID,
        movement_type: InventoryMovementType,
        items: list[dict[str, Any]],
        description: Optional[str] = None,
        reference_type: Optional[str] = None,
        reference_id: Optional[UUID] = None,
        movement_date: Optional[datetime] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> InventoryMovement:
        """Create an inventory movement."""
        await self._validate_warehouse(organization_id, warehouse_id)

        # Validate all products
        for item in items:
            await self._validate_product(organization_id, item["product_id"])

        # Create movement
        movement = await self._movement_repo.create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            movement_type=movement_type,
            created_by=actor_id,
            description=description,
            reference_type=reference_type,
            reference_id=reference_id,
            movement_date=movement_date or datetime.utcnow(),
            metadata=metadata,
        )

        # Create movement items and update balances
        for item_data in items:
            product_id = item_data["product_id"]
            variant_id = item_data.get("variant_id")
            quantity = item_data["quantity"]

            # Get balance
            balance = await self._balance_repo.get_or_create(
                organization_id=organization_id,
                warehouse_id=warehouse_id,
                product_id=product_id,
                variant_id=variant_id,
            )

            before_quantity = balance.quantity_on_hand

            # Update balance based on movement type
            if movement_type in [
                InventoryMovementType.INBOUND,
                InventoryMovementType.RECEIPT,
                InventoryMovementType.TRANSFER_IN,
            ]:
                balance.add_stock(quantity)
            elif movement_type in [
                InventoryMovementType.OUTBOUND,
                InventoryMovementType.SHIPMENT,
                InventoryMovementType.TRANSFER_OUT,
            ]:
                try:
                    balance.remove_stock(quantity)
                except ValueError as e:
                    raise InsufficientInventoryError(str(e))
            elif movement_type in [
                InventoryMovementType.ADJUSTMENT,
                InventoryMovementType.COUNT_ADJUSTMENT,
            ]:
                # Adjustment handled separately
                balance.add_stock(quantity)

            # Create movement item
            movement_item = InventoryMovementItem.create(
                movement_id=movement.id,
                product_id=product_id,
                variant_id=variant_id,
                quantity=quantity,
                quantity_before=before_quantity,
                quantity_after=balance.quantity_on_hand,
                unit_cost=item_data.get("unit_cost"),
            )
            movement_item.calculate_totals()
            self._session.add(movement_item)

        await self._session.flush()

        # Check for low stock alerts
        for item in items:
            balance = await self._balance_repo.get_by_warehouse_product(
                warehouse_id=warehouse_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )
            if balance:
                await self._check_low_stock_alert(balance)

        logger.info(
            "inventory_movement_created",
            movement_id=str(movement.id),
            actor_id=str(actor_id),
            warehouse_id=str(warehouse_id),
            movement_type=movement_type,
        )

        return movement

    async def approve_movement(
        self,
        movement_id: UUID,
        approved_by: UUID,
    ) -> InventoryMovement:
        """Approve an inventory movement."""
        movement = await self._movement_repo.get_by_id_or_raise(movement_id)

        if movement.status != InventoryMovementStatus.PENDING:
            raise ValidationError(f"Cannot approve movement with status {movement.status}")

        movement.approve(approved_by)
        await self._session.flush()

        logger.info(
            "inventory_movement_approved",
            movement_id=str(movement.id),
            approved_by=str(approved_by),
        )

        return movement

    async def get_movements(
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
        """Get inventory movements with filters."""
        return await self._movement_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            movement_type=movement_type,
            status=status,
            warehouse_id=warehouse_id,
            start_date=start_date,
            end_date=end_date,
        )

    # ===== Stock Reservation Operations =====

    async def create_reservation(
        self,
        organization_id: UUID,
        actor_id: UUID,
        warehouse_id: UUID,
        product_id: UUID,
        reference_type: str,
        reference_id: UUID,
        quantity: int,
        variant_id: Optional[UUID] = None,
        reference_item_id: Optional[UUID] = None,
        expires_at: Optional[datetime] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> StockReservation:
        """Create a stock reservation."""
        await self._validate_warehouse(organization_id, warehouse_id)
        await self._validate_product(organization_id, product_id)

        # Get balance
        balance = await self._balance_repo.get_or_create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id,
        )

        # Reserve stock
        try:
            balance.reserve_stock(quantity)
        except ValueError as e:
            raise InsufficientInventoryError(str(e))

        # Create reservation
        reservation = await self._reservation_repo.create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            variant_id=variant_id,
            reference_type=reference_type,
            reference_id=reference_id,
            reference_item_id=reference_item_id,
            quantity=quantity,
            status=StockReservationStatus.CONFIRMED,
            expires_at=expires_at or (datetime.utcnow() + timedelta(days=7)),
            metadata=metadata,
        )

        await self._session.flush()

        logger.info(
            "stock_reservation_created",
            reservation_id=str(reservation.id),
            actor_id=str(actor_id),
            product_id=str(product_id),
            quantity=quantity,
        )

        return reservation

    async def fulfill_reservation(
        self,
        reservation_id: UUID,
        actor_id: UUID,
        quantity: int,
    ) -> StockReservation:
        """Fulfill a stock reservation."""
        reservation = await self._reservation_repo.get_by_id_or_raise(reservation_id)

        if reservation.status not in [
            StockReservationStatus.PENDING,
            StockReservationStatus.CONFIRMED,
            StockReservationStatus.PARTIALLY_FULFILLED,
        ]:
            raise ValidationError(
                f"Cannot fulfill reservation with status {reservation.status}"
            )

        try:
            reservation.fulfill(quantity)
        except ValueError as e:
            raise ValidationError(str(e))

        # Release fulfilled stock from balance
        balance = await self._balance_repo.get_by_warehouse_product(
            warehouse_id=reservation.warehouse_id,
            product_id=reservation.product_id,
            variant_id=reservation.variant_id,
        )
        if balance:
            balance.release_reservation(quantity)

        await self._session.flush()

        logger.info(
            "stock_reservation_fulfilled",
            reservation_id=str(reservation.id),
            actor_id=str(actor_id),
            quantity=quantity,
        )

        return reservation

    async def cancel_reservation(
        self,
        reservation_id: UUID,
        actor_id: UUID,
    ) -> StockReservation:
        """Cancel a stock reservation."""
        reservation = await self._reservation_repo.get_by_id_or_raise(reservation_id)

        if reservation.status in [
            StockReservationStatus.FULFILLED,
            StockReservationStatus.CANCELLED,
            StockReservationStatus.EXPIRED,
        ]:
            raise ValidationError(
                f"Cannot cancel reservation with status {reservation.status}"
            )

        # Release reserved stock
        remaining = reservation.remaining_quantity()
        if remaining > 0:
            balance = await self._balance_repo.get_by_warehouse_product(
                warehouse_id=reservation.warehouse_id,
                product_id=reservation.product_id,
                variant_id=reservation.variant_id,
            )
            if balance:
                balance.release_reservation(remaining)

        reservation.cancel()
        await self._session.flush()

        logger.info(
            "stock_reservation_cancelled",
            reservation_id=str(reservation.id),
            actor_id=str(actor_id),
        )

        return reservation

    # ===== Stock Transfer Operations =====

    async def create_transfer(
        self,
        organization_id: UUID,
        requested_by: UUID,
        source_warehouse_id: UUID,
        destination_warehouse_id: UUID,
        items: list[dict[str, Any]],
        description: Optional[str] = None,
        expected_delivery_date: Optional[datetime] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> StockTransfer:
        """Create a stock transfer."""
        await self._validate_warehouse(organization_id, source_warehouse_id)
        await self._validate_warehouse(organization_id, destination_warehouse_id)

        if source_warehouse_id == destination_warehouse_id:
            raise ValidationError("Source and destination warehouses must be different")

        # Validate products and check stock
        for item in items:
            await self._validate_product(organization_id, item["product_id"])
            balance = await self._balance_repo.get_by_warehouse_product(
                warehouse_id=source_warehouse_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )
            if balance is None or balance.quantity_available < item["quantity_requested"]:
                raise InsufficientInventoryError(
                    f"Insufficient stock for product {item['product_id']}"
                )

        # Generate transfer number
        transfer_number = f"TRF-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

        # Create transfer
        transfer = await self._transfer_repo.create(
            organization_id=organization_id,
            source_warehouse_id=source_warehouse_id,
            destination_warehouse_id=destination_warehouse_id,
            transfer_number=transfer_number,
            requested_by=requested_by,
            description=description,
            expected_delivery_date=expected_delivery_date,
            metadata=metadata,
        )

        # Create transfer items
        for item_data in items:
            transfer_item = StockTransferItem.create(
                transfer_id=transfer.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity_requested=item_data["quantity_requested"],
                unit_cost=item_data.get("unit_cost"),
            )
            self._session.add(transfer_item)

        await self._session.flush()

        logger.info(
            "stock_transfer_created",
            transfer_id=str(transfer.id),
            requested_by=str(requested_by),
            source_warehouse=str(source_warehouse_id),
            destination_warehouse=str(destination_warehouse_id),
        )

        return transfer

    async def approve_transfer(
        self,
        transfer_id: UUID,
        approved_by: UUID,
    ) -> StockTransfer:
        """Approve a stock transfer."""
        transfer = await self._transfer_repo.get_by_id_or_raise(transfer_id)

        if transfer.status != StockTransferStatus.PENDING:
            raise ValidationError(
                f"Cannot approve transfer with status {transfer.status}"
            )

        transfer.approve(approved_by)
        await self._session.flush()

        logger.info(
            "stock_transfer_approved",
            transfer_id=str(transfer.id),
            approved_by=str(approved_by),
        )

        return transfer

    async def ship_transfer(
        self,
        transfer_id: UUID,
        shipped_by: UUID,
        items: Optional[list[dict[str, Any]]] = None,
    ) -> StockTransfer:
        """Ship a stock transfer."""
        transfer = await self._transfer_repo.get_by_id_or_raise(transfer_id)

        if transfer.status != StockTransferStatus.APPROVED:
            raise ValidationError(
                f"Cannot ship transfer with status {transfer.status}"
            )

        # Process items
        for item in transfer.items:
            if items:
                # Find matching item in shipment
                shipment = next(
                    (i for i in items if i.get("item_id") == str(item.id)),
                    None,
                )
                if shipment:
                    item.ship(shipment.get("quantity"))
                else:
                    item.ship()
            else:
                item.ship()

        transfer.ship()
        await self._session.flush()

        logger.info(
            "stock_transfer_shipped",
            transfer_id=str(transfer.id),
            shipped_by=str(shipped_by),
        )

        return transfer

    async def receive_transfer(
        self,
        transfer_id: UUID,
        received_by: UUID,
        items: Optional[list[dict[str, Any]]] = None,
    ) -> StockTransfer:
        """Receive a stock transfer."""
        transfer = await self._transfer_repo.get_by_id_or_raise(transfer_id)

        if transfer.status not in [
            StockTransferStatus.SHIPPED,
            StockTransferStatus.APPROVED,
        ]:
            raise ValidationError(
                f"Cannot receive transfer with status {transfer.status}"
            )

        # Process receiving items
        for item in transfer.items:
            if items:
                receipt = next(
                    (i for i in items if i.get("item_id") == str(item.id)),
                    None,
                )
                if receipt:
                    item.receive(receipt.get("quantity"))
                else:
                    item.receive()
            else:
                item.receive()

            # Update stock balances
            # Remove from source warehouse if not already removed
            if transfer.status == StockTransferStatus.SHIPPED:
                source_balance = await self._balance_repo.get_by_warehouse_product(
                    warehouse_id=transfer.source_warehouse_id,
                    product_id=item.product_id,
                    variant_id=item.variant_id,
                )
                if source_balance:
                    source_balance.remove_stock(item.quantity_shipped)

            # Add to destination warehouse
            dest_balance = await self._balance_repo.get_or_create(
                organization_id=transfer.organization_id,
                warehouse_id=transfer.destination_warehouse_id,
                product_id=item.product_id,
                variant_id=item.variant_id,
            )
            dest_balance.add_stock(item.quantity_received)

        transfer.receive()
        await self._session.flush()

        logger.info(
            "stock_transfer_received",
            transfer_id=str(transfer.id),
            received_by=str(received_by),
        )

        return transfer

    # ===== Inventory Count Operations =====

    async def create_count(
        self,
        organization_id: UUID,
        created_by: UUID,
        warehouse_id: UUID,
        items: list[dict[str, Any]],
        count_type: str = "full",
        description: Optional[str] = None,
        scheduled_date: Optional[datetime] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> InventoryCount:
        """Create an inventory count."""
        await self._validate_warehouse(organization_id, warehouse_id)

        # Generate count number
        count_number = f"CNT-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

        # Create count
        count = await self._count_repo.create(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            count_number=count_number,
            created_by=created_by,
            count_type=count_type,
            description=description,
            scheduled_date=scheduled_date,
            metadata=metadata,
        )

        # Create count items
        for item_data in items:
            # Get current system quantity
            balance = await self._balance_repo.get_by_warehouse_product(
                warehouse_id=warehouse_id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
            )
            system_quantity = balance.quantity_on_hand if balance else 0

            count_item = InventoryCountItem.create(
                count_id=count.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                system_quantity=system_quantity,
                notes=item_data.get("notes"),
            )
            self._session.add(count_item)

        await self._session.flush()

        logger.info(
            "inventory_count_created",
            count_id=str(count.id),
            created_by=str(created_by),
            warehouse_id=str(warehouse_id),
        )

        return count

    async def start_count(
        self,
        count_id: UUID,
        started_by: UUID,
    ) -> InventoryCount:
        """Start an inventory count."""
        count = await self._count_repo.get_by_id_or_raise(count_id)

        if count.status != InventoryCountStatus.PENDING:
            raise ValidationError(f"Cannot start count with status {count.status}")

        count.start()
        await self._session.flush()

        logger.info(
            "inventory_count_started",
            count_id=str(count.id),
            started_by=str(started_by),
        )

        return count

    async def record_count_items(
        self,
        count_id: UUID,
        counted_by: UUID,
        items: list[dict[str, Any]],
    ) -> InventoryCount:
        """Record counted quantities."""
        count = await self._count_repo.get_by_id_or_raise(count_id)

        if count.status != InventoryCountStatus.IN_PROGRESS:
            raise ValidationError(f"Cannot record items for count with status {count.status}")

        # Find and update count items
        for item_data in items:
            count_item = next(
                (
                    i for i in count.items
                    if i.product_id == item_data["product_id"]
                    and i.variant_id == item_data.get("variant_id")
                ),
                None,
            )
            if count_item:
                count_item.record_count(
                    counted_quantity=item_data["counted_quantity"],
                    counted_by=counted_by,
                )
                count_item.notes = item_data.get("notes", count_item.notes)

        await self._session.flush()

        logger.info(
            "inventory_count_items_recorded",
            count_id=str(count.id),
            counted_by=str(counted_by),
            item_count=len(items),
        )

        return count

    async def complete_count(
        self,
        count_id: UUID,
        completed_by: UUID,
        apply_adjustments: bool = True,
    ) -> InventoryCount:
        """Complete an inventory count."""
        count = await self._count_repo.get_by_id_or_raise(count_id)

        if count.status != InventoryCountStatus.IN_PROGRESS:
            raise ValidationError(f"Cannot complete count with status {count.status}")

        # Verify all items have been counted
        uncounted = [i for i in count.items if i.counted_quantity is None]
        if uncounted:
            raise ValidationError(
                f"Not all items have been counted: {len(uncounted)} remaining"
            )

        # Apply adjustments if requested
        if apply_adjustments:
            for item in count.items:
                if item.counted_quantity is not None and item.counted_quantity != item.system_quantity:
                    # Calculate adjustment
                    adjustment = item.counted_quantity - item.system_quantity
                    item.apply_adjustment(adjustment)

                    if adjustment != 0:
                        # Update stock balance
                        balance = await self._balance_repo.get_by_warehouse_product(
                            warehouse_id=count.warehouse_id,
                            product_id=item.product_id,
                            variant_id=item.variant_id,
                        )
                        if balance:
                            if adjustment > 0:
                                balance.add_stock(adjustment)
                            else:
                                balance.remove_stock(abs(adjustment))

                        # Create adjustment movement
                        movement = await self._movement_repo.create(
                            organization_id=count.organization_id,
                            warehouse_id=count.warehouse_id,
                            movement_type=InventoryMovementType.COUNT_ADJUSTMENT,
                            created_by=completed_by,
                            reference_type="inventory_count",
                            reference_id=count.id,
                            description=f"Count adjustment from #{count.count_number}",
                            status=InventoryMovementStatus.COMPLETED,
                        )

                        movement_item = InventoryMovementItem.create(
                            movement_id=movement.id,
                            product_id=item.product_id,
                            variant_id=item.variant_id,
                            quantity=abs(adjustment),
                            quantity_before=item.system_quantity,
                            quantity_after=item.counted_quantity,
                        )
                        self._session.add(movement_item)

            count.adjustments_made = True

        count.complete(completed_by)
        await self._session.flush()

        logger.info(
            "inventory_count_completed",
            count_id=str(count.id),
            completed_by=str(completed_by),
            adjustments_made=apply_adjustments,
        )

        return count

    # ===== Low Stock Alert Operations =====

    async def get_alerts(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        unresolved_only: bool = True,
    ) -> Tuple[list[LowStockAlert], int]:
        """Get low stock alerts."""
        if unresolved_only:
            return await self._alert_repo.get_unresolved(
                organization_id=organization_id,
                limit=limit,
                offset=offset,
            )

        alerts, total = await self._alert_repo.get_unresolved(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
        )
        return alerts, total

    async def resolve_alert(
        self,
        alert_id: UUID,
        resolved_by: UUID,
    ) -> LowStockAlert:
        """Resolve a low stock alert."""
        alert = await self._alert_repo.get_by_id(alert_id)
        if alert is None:
            raise ResourceNotFoundError("LowStockAlert", str(alert_id))

        if alert.is_resolved:
            raise ValidationError("Alert is already resolved")

        alert.resolve(resolved_by)
        await self._session.flush()

        logger.info(
            "low_stock_alert_resolved",
            alert_id=str(alert.id),
            resolved_by=str(resolved_by),
        )

        return alert