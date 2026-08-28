"""Purchasing module business logic layer.

Implements purchasing domain operations with proper transaction management,
inventory integration, and approval workflows.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    PurchaseOrderStatus,
    PurchaseOrderType,
    RequisitionStatus,
    ReturnStatus,
)
from app.core.exceptions import (
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.catalog.repository import ProductRepository, ProductVariantRepository
from app.modules.crm.repository import SupplierRepository
from app.modules.identity.repository import UserRepository
from app.modules.inventory.repository import StockBalanceRepository
from app.modules.inventory.service import InventoryService
from app.modules.organization.repository import WarehouseRepository
from app.modules.purchasing.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseRequisition,
    PurchaseRequisitionItem,
    PurchaseReturn,
    PurchaseReturnItem,
)
from app.modules.purchasing.repository import (
    GoodsReceiptRepository,
    PurchaseOrderRepository,
    PurchaseRequisitionRepository,
    PurchaseReturnRepository,
)

logger = get_logger(__name__)


class PurchasingService:
    """Purchasing service handling domain logic and business invariants."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize purchasing service."""
        self._session = session
        self._requisition_repo = PurchaseRequisitionRepository(session)
        self._order_repo = PurchaseOrderRepository(session)
        self._receipt_repo = GoodsReceiptRepository(session)
        self._return_repo = PurchaseReturnRepository(session)
        self._supplier_repo = SupplierRepository(session)
        self._product_repo = ProductRepository(session)
        self._variant_repo = ProductVariantRepository(session)
        self._warehouse_repo = WarehouseRepository(session)
        self._stock_balance_repo = StockBalanceRepository(session)
        self._user_repo = UserRepository(session)
        self._inventory_service = InventoryService(session)

    # ===== Number Generation =====

    def _generate_requisition_number(self) -> str:
        """Generate a unique requisition number."""
        return f"REQ-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_order_number(self) -> str:
        """Generate a unique order number."""
        return f"PO-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_receipt_number(self) -> str:
        """Generate a unique receipt number."""
        return f"GRN-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_return_number(self) -> str:
        """Generate a unique return number."""
        return f"RET-{datetime.utcnow().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    # ===== Requisition Operations =====

    async def create_requisition(
        self,
        organization_id: UUID,
        title: str,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PurchaseRequisition:
        """Create a new purchase requisition."""
        # Validate products
        for item in items:
            product = await self._product_repo.get_by_id(item["product_id"])
            if not product:
                raise ResourceNotFoundError("Product", str(item["product_id"]))

        # Generate requisition number
        requisition_number = self._generate_requisition_number()

        # Create requisition
        requisition = await self._requisition_repo.create(
            organization_id=organization_id,
            requisition_number=requisition_number,
            title=title,
            requested_by=actor_id,
            **kwargs,
        )

        # Create items
        for item_data in items:
            item = PurchaseRequisitionItem.create(
                requisition_id=requisition.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=item_data["quantity"],
                unit_price=item_data.get("unit_price"),
                notes=item_data.get("notes"),
            )
            if item.unit_price and item.quantity:
                item.total = item.unit_price * item.quantity
            self._session.add(item)

        await self._session.flush()

        logger.info(
            "purchase_requisition_created",
            requisition_id=str(requisition.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return requisition

    async def get_requisition(self, requisition_id: UUID) -> PurchaseRequisition:
        """Get a requisition by ID."""
        return await self._requisition_repo.get_by_id_or_raise(requisition_id)

    async def get_requisitions(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[PurchaseRequisition], int]:
        """Get requisitions with filters."""
        return await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def approve_requisition(
        self,
        requisition_id: UUID,
        approved_by: UUID,
    ) -> PurchaseRequisition:
        """Approve a requisition."""
        requisition = await self._requisition_repo.get_by_id_or_raise(requisition_id)

        if requisition.status != RequisitionStatus.PENDING_APPROVAL:
            raise ValidationError(
                f"Cannot approve requisition with status {requisition.status}"
            )

        requisition.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_requisition_approved",
            requisition_id=str(requisition.id),
            approved_by=str(approved_by),
        )

        return requisition

    # ===== Purchase Order Operations =====

    async def create_order_from_requisition(
        self,
        requisition_id: UUID,
        supplier_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Tuple[PurchaseRequisition, PurchaseOrder]:
        """Create a purchase order from a requisition."""
        requisition = await self._requisition_repo.get_by_id_or_raise(requisition_id)

        if requisition.status != RequisitionStatus.APPROVED:
            raise ValidationError(
                f"Cannot create order from requisition with status {requisition.status}"
            )

        # Validate supplier
        supplier = await self._supplier_repo.get_by_id(supplier_id)
        if not supplier:
            raise ResourceNotFoundError("Supplier", str(supplier_id))

        if supplier.organization_id != requisition.organization_id:
            raise ValidationError("Supplier does not belong to the organization")

        # Generate order number
        order_number = self._generate_order_number()

        # Create order
        order = await self._order_repo.create(
            organization_id=requisition.organization_id,
            supplier_id=supplier_id,
            order_number=order_number,
            created_by=actor_id,
            notes=kwargs.get("notes"),
            expected_delivery_date=kwargs.get("expected_delivery_date"),
            shipping_address=kwargs.get("shipping_address"),
            billing_address=kwargs.get("billing_address"),
            shipping_method=kwargs.get("shipping_method"),
            payment_terms=kwargs.get("payment_terms"),
            currency=kwargs.get("currency", "USD"),
            order_type=kwargs.get("order_type", PurchaseOrderType.STANDARD),
        )

        # Copy items from requisition to order
        for req_item in requisition.items:
            order_item = PurchaseOrderItem.create(
                order_id=order.id,
                product_id=req_item.product_id,
                variant_id=req_item.variant_id,
                quantity=req_item.quantity,
                unit_price=req_item.unit_price or Decimal(0),
            )
            order_item.calculate_totals()
            self._session.add(order_item)

        # Calculate totals
        order.calculate_totals()
        await self._session.flush()

        # Update requisition
        requisition.convert(order.id)
        await self._session.flush()

        logger.info(
            "purchase_order_created_from_requisition",
            order_id=str(order.id),
            requisition_id=str(requisition.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return requisition, order

    async def create_order(
        self,
        organization_id: UUID,
        supplier_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PurchaseOrder:
        """Create a new purchase order."""
        # Validate supplier
        supplier = await self._supplier_repo.get_by_id(supplier_id)
        if not supplier:
            raise ResourceNotFoundError("Supplier", str(supplier_id))

        if supplier.organization_id != organization_id:
            raise ValidationError("Supplier does not belong to the organization")

        # Validate products
        for item in items:
            product = await self._product_repo.get_by_id(item["product_id"])
            if not product:
                raise ResourceNotFoundError("Product", str(item["product_id"]))

        # Generate order number
        order_number = self._generate_order_number()

        # Create order
        order = await self._order_repo.create(
            organization_id=organization_id,
            supplier_id=supplier_id,
            order_number=order_number,
            created_by=actor_id,
            **kwargs,
        )

        # Create items
        for item_data in items:
            order_item = PurchaseOrderItem.create(
                order_id=order.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                discount_type=item_data.get("discount_type"),
                discount_value=item_data.get("discount_value"),
                tax_rate=item_data.get("tax_rate"),
            )
            order_item.calculate_totals()
            self._session.add(order_item)

        # Calculate totals
        order.calculate_totals()
        await self._session.flush()

        logger.info(
            "purchase_order_created",
            order_id=str(order.id),
            supplier_id=str(supplier_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return order

    async def get_order(self, order_id: UUID) -> PurchaseOrder:
        """Get an order by ID."""
        return await self._order_repo.get_by_id_or_raise(order_id)

    async def get_orders(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[PurchaseOrder], int]:
        """Get orders with filters."""
        return await self._order_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def approve_order(
        self,
        order_id: UUID,
        approved_by: UUID,
    ) -> PurchaseOrder:
        """Approve a purchase order."""
        order = await self._order_repo.get_by_id_or_raise(order_id)

        if order.status != PurchaseOrderStatus.PENDING_APPROVAL:
            raise ValidationError(
                f"Cannot approve order with status {order.status}"
            )

        order.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_order_approved",
            order_id=str(order.id),
            approved_by=str(approved_by),
        )

        return order

    # ===== Goods Receipt Operations =====

    async def create_receipt(
        self,
        order_id: UUID,
        warehouse_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> GoodsReceipt:
        """Create a goods receipt."""
        order = await self._order_repo.get_by_id_or_raise(order_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Cannot receive a {order.status} order")

        # Validate warehouse
        warehouse = await self._warehouse_repo.get_by_id(warehouse_id)
        if not warehouse:
            raise ResourceNotFoundError("Warehouse", str(warehouse_id))

        if warehouse.organization_id != order.organization_id:
            raise ValidationError("Warehouse does not belong to the organization")

        # Validate items and update order items
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if not order_item:
                raise ResourceNotFoundError(
                    "OrderItem",
                    str(item_data["order_item_id"])
                )

            if item_data["quantity"] > order_item.remaining_to_receive():
                raise ValidationError(
                    f"Quantity exceeds remaining to receive for item {order_item.product_id}"
                )

        # Generate receipt number
        receipt_number = self._generate_receipt_number()

        # Create receipt
        receipt = await self._receipt_repo.create(
            organization_id=order.organization_id,
            order_id=order.id,
            warehouse_id=warehouse_id,
            receipt_number=receipt_number,
            notes=kwargs.get("notes"),
            receipt_date=kwargs.get("receipt_date") or datetime.utcnow(),
        )

        # Create receipt items and update stock
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if order_item:
                # Create receipt item
                receipt_item = GoodsReceiptItem.create(
                    receipt_id=receipt.id,
                    order_item_id=order_item.id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                    quantity=item_data["quantity"],
                    unit_price=item_data.get("unit_price", order_item.unit_price),
                    notes=item_data.get("notes"),
                )
                self._session.add(receipt_item)

                # Update order item received quantity
                order_item.quantity_received += item_data["quantity"]

                # Add stock to inventory
                balance = await self._stock_balance_repo.get_or_create(
                    organization_id=order.organization_id,
                    warehouse_id=warehouse_id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                )
                balance.add_stock(item_data["quantity"])

        await self._session.flush()

        # Check if order is fully received
        if order.is_fully_received():
            order.receive(actor_id)
        elif order.is_partially_received():
            order.status = PurchaseOrderStatus.PARTIALLY_RECEIVED

        # Complete the receipt
        receipt.complete(actor_id)
        await self._session.flush()

        logger.info(
            "goods_receipt_created",
            receipt_id=str(receipt.id),
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return receipt

    async def get_receipt(self, receipt_id: UUID) -> GoodsReceipt:
        """Get a receipt by ID."""
        return await self._receipt_repo.get_by_id_or_raise(receipt_id)

    async def get_receipts(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[GoodsReceipt], int]:
        """Get receipts with filters."""
        return await self._receipt_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    # ===== Purchase Return Operations =====

    async def create_return(
        self,
        order_id: UUID,
        reason: str,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PurchaseReturn:
        """Create a purchase return."""
        order = await self._order_repo.get_by_id_or_raise(order_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Cannot return a {order.status} order")

        # Validate items
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if not order_item:
                raise ResourceNotFoundError(
                    "OrderItem",
                    str(item_data["order_item_id"])
                )

            if not order_item.can_return():
                raise ValidationError(
                    f"Item {order_item.product_id} cannot be returned "
                    f"(received: {order_item.quantity_received}, "
                    f"returned: {order_item.quantity_returned})"
                )

        # Generate return number
        return_number = self._generate_return_number()

        # Create return
        return_ = await self._return_repo.create(
            organization_id=order.organization_id,
            order_id=order.id,
            supplier_id=order.supplier_id,
            return_number=return_number,
            reason=reason,
            created_by=actor_id,
            return_date=kwargs.get("return_date") or datetime.utcnow(),
            notes=kwargs.get("notes"),
        )

        # Create return items and update stock
        for item_data in items:
            order_item = next(
                (i for i in order.items if i.id == item_data["order_item_id"]),
                None,
            )
            if order_item:
                # Create return item
                return_item = PurchaseReturnItem.create(
                    return_id=return_.id,
                    order_item_id=order_item.id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                    quantity=item_data["quantity"],
                    unit_price=item_data.get("unit_price", order_item.unit_price),
                    reason=item_data.get("reason"),
                )
                self._session.add(return_item)

                # Update order item returned quantity
                order_item.quantity_returned += item_data["quantity"]

                # Remove stock from inventory
                # For simplicity, we'll use the most recent receipt's warehouse
                receipts = await self._receipt_repo.get_by_order(order_id)
                if receipts:
                    latest_receipt = receipts[0]
                    balance = await self._stock_balance_repo.get_by_warehouse_product(
                        warehouse_id=latest_receipt.warehouse_id,
                        product_id=order_item.product_id,
                        variant_id=order_item.variant_id,
                    )
                    if balance:
                        balance.remove_stock(item_data["quantity"])

        await self._session.flush()

        logger.info(
            "purchase_return_created",
            return_id=str(return_.id),
            order_id=str(order.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return return_

    async def approve_return(
        self,
        return_id: UUID,
        approved_by: UUID,
    ) -> PurchaseReturn:
        """Approve a purchase return."""
        return_ = await self._return_repo.get_by_id_or_raise(return_id)

        if return_.status != ReturnStatus.PENDING:
            raise ValidationError(
                f"Cannot approve return with status {return_.status}"
            )

        return_.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_return_approved",
            return_id=str(return_.id),
            approved_by=str(approved_by),
        )

        return return_

    async def mark_return_credited(
        self,
        return_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> PurchaseReturn:
        """Mark a return as credited."""
        return_ = await self._return_repo.get_by_id_or_raise(return_id)

        if return_.status != ReturnStatus.APPROVED:
            raise ValidationError(
                f"Cannot credit return with status {return_.status}"
            )

        return_.mark_credited()
        await self._session.flush()

        logger.info(
            "purchase_return_credited",
            return_id=str(return_.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return return_

    # ===== Summary Operations =====

    async def get_purchase_summary(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get purchase summary statistics."""
        # Get requisition counts
        requisitions, _ = await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            limit=1,
        )
        total_requisitions = len(requisitions)

        # Get order summary
        order_summary = await self._order_repo.get_purchase_summary(organization_id)

        # Get pending approvals
        pending_requisitions, _ = await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            status=RequisitionStatus.PENDING_APPROVAL,
            limit=1,
        )
        pending_orders, _ = await self._order_repo.get_by_organization(
            organization_id=organization_id,
            status=PurchaseOrderStatus.PENDING_APPROVAL,
            limit=1,
        )

        # Get overdue orders
        overdue_orders, _ = await self._order_repo.get_by_organization(
            organization_id=organization_id,
            status=PurchaseOrderStatus.APPROVED,
            limit=100,
        )
        overdue_count = len([o for o in overdue_orders if o.expected_delivery_date and o.expected_delivery_date < datetime.utcnow()])

        return {
            "total_requisitions": total_requisitions,
            "total_orders": order_summary["total_orders"],
            "total_purchase_value": order_summary["total_purchase_value"],
            "pending_approvals": len(pending_requisitions) + len(pending_orders),
            "overdue_orders": overdue_count,
            "by_status": order_summary["by_status"],
        }