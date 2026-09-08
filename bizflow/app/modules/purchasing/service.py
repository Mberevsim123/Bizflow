"""Purchasing module business logic layer.

Implements purchasing domain operations with proper transaction management,
inventory integration, tenant isolation, and approval workflows.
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
from app.common.utils import utc_now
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
    """Purchasing service handling domain logic, business invariants, and tenant boundaries."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize purchasing service dependencies."""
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

    # ===== Number Generation Helpers =====

    def _generate_requisition_number(self) -> str:
        """Generate a unique, chronological requisition number."""
        now_str = utc_now().strftime("%Y%m%d")
        return f"REQ-{now_str}-{uuid4().hex[:8].upper()}"

    def _generate_order_number(self) -> str:
        """Generate a unique, chronological order number."""
        now_str = utc_now().strftime("%Y%m%d")
        return f"PO-{now_str}-{uuid4().hex[:8].upper()}"

    def _generate_receipt_number(self) -> str:
        """Generate a unique, chronological receipt number."""
        now_str = utc_now().strftime("%Y%m%d")
        return f"GRN-{now_str}-{uuid4().hex[:8].upper()}"

    def _generate_return_number(self) -> str:
        """Generate a unique, chronological return number."""
        now_str = utc_now().strftime("%Y%m%d")
        return f"RET-{now_str}-{uuid4().hex[:8].upper()}"

    # ===== Requisition Operations =====

    async def create_requisition(
        self,
        organization_id: UUID,
        title: str,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        description: Optional[str] = None,
        department: Optional[str] = None,
        priority: str = "medium",
        required_date: Optional[datetime] = None,
        notes: Optional[str] = None,
        metadata_: Optional[dict[str, Any]] = None,
    ) -> PurchaseRequisition:
        """Create a new purchase requisition within tenant scope."""
        self._validate_unique_order_item_lines(items)
        for item in items:
            await self._validate_catalog_item(
                organization_id=organization_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )

        requisition_number = self._generate_requisition_number()

        requisition = await self._requisition_repo.create(
            organization_id=organization_id,
            requisition_number=requisition_number,
            title=title,
            description=description,
            department=department,
            priority=priority,
            required_date=required_date,
            notes=notes,
            requested_by=actor_id,
            status=RequisitionStatus.DRAFT,
            metadata_=metadata_,
        )

        for item_data in items:
            unit_price = Decimal(str(item_data["unit_price"])) if item_data.get("unit_price") is not None else None
            qty = int(item_data["quantity"])
            total = (unit_price * qty) if unit_price is not None else None

            item = PurchaseRequisitionItem.create(
                requisition_id=requisition.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=qty,
                unit_price=unit_price,
                notes=item_data.get("notes"),
                metadata_=item_data.get("metadata_"),
            )
            item.total = total
            self._session.add(item)

        await self._session.flush()

        logger.info(
            "purchase_requisition_created",
            requisition_id=str(requisition.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return requisition

    async def get_requisition(
        self,
        requisition_id: UUID,
        organization_id: UUID,
    ) -> PurchaseRequisition:
        """Get a requisition by ID ensuring tenant boundaries."""
        return await self._requisition_repo.get_by_id_or_raise(requisition_id, organization_id)

    async def get_requisitions(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[PurchaseRequisition], int]:
        """Get paginated requisitions filtered by organization."""
        return await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def update_requisition(
        self,
        requisition_id: UUID,
        organization_id: UUID,
        update_data: dict[str, Any],
    ) -> PurchaseRequisition:
        """Update requisition with state checks and tenant validation."""
        requisition = await self.get_requisition(requisition_id, organization_id)

        if requisition.status not in [RequisitionStatus.DRAFT, RequisitionStatus.PENDING_APPROVAL]:
            raise ValidationError(f"Cannot update requisition with status {requisition.status}")

        updated_requisition = await self._requisition_repo.update(
            requisition,
            **update_data,
        )
        await self._session.flush()
        return updated_requisition

    async def approve_requisition(
        self,
        requisition_id: UUID,
        organization_id: UUID,
        approved_by: UUID,
    ) -> PurchaseRequisition:
        """Approve a purchase requisition."""
        requisition = await self.get_requisition(requisition_id, organization_id)

        if requisition.status not in [RequisitionStatus.DRAFT, RequisitionStatus.PENDING_APPROVAL]:
            raise ValidationError(
                f"Cannot approve requisition with status {requisition.status}"
            )

        requisition.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_requisition_approved",
            requisition_id=str(requisition.id),
            organization_id=str(organization_id),
            approved_by=str(approved_by),
        )

        return requisition

    # ===== Purchase Order Operations =====

    async def create_order_from_requisition(
        self,
        requisition_id: UUID,
        organization_id: UUID,
        supplier_id: UUID,
        actor_id: Optional[UUID] = None,
        notes: Optional[str] = None,
        expected_delivery_date: Optional[datetime] = None,
    ) -> Tuple[PurchaseRequisition, PurchaseOrder]:
        """Convert an approved purchase requisition into a formal purchase order."""
        requisition = await self.get_requisition(requisition_id, organization_id)

        if requisition.status != RequisitionStatus.APPROVED:
            raise ValidationError(
                f"Cannot create order from requisition with status {requisition.status}"
            )

        await self._supplier_repo.get_by_id_or_raise(supplier_id, organization_id)

        order_number = self._generate_order_number()

        order = await self._order_repo.create(
            organization_id=organization_id,
            supplier_id=supplier_id,
            order_number=order_number,
            status=PurchaseOrderStatus.DRAFT,
            created_by=actor_id,
            notes=notes or requisition.notes,
            expected_delivery_date=expected_delivery_date or requisition.required_date,
            currency="USD",
            order_type=PurchaseOrderType.STANDARD,
        )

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

        order.calculate_totals()
        requisition.convert(order.id)

        await self._session.flush()

        logger.info(
            "purchase_order_created_from_requisition",
            order_id=str(order.id),
            requisition_id=str(requisition.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return requisition, order

    async def create_order(
        self,
        organization_id: UUID,
        supplier_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        order_type: PurchaseOrderType = PurchaseOrderType.STANDARD,
        expected_delivery_date: Optional[datetime] = None,
        currency: str = "USD",
        shipping_address: Optional[dict[str, Any]] = None,
        billing_address: Optional[dict[str, Any]] = None,
        shipping_method: Optional[str] = None,
        payment_terms: Optional[str] = None,
        notes: Optional[str] = None,
        metadata_: Optional[dict[str, Any]] = None,
    ) -> PurchaseOrder:
        """Create a direct purchase order."""
        await self._supplier_repo.get_by_id_or_raise(supplier_id, organization_id)

        self._validate_unique_order_item_lines(items)
        for item in items:
            await self._validate_catalog_item(
                organization_id=organization_id,
                product_id=item["product_id"],
                variant_id=item.get("variant_id"),
            )

        order_number = self._generate_order_number()

        order = await self._order_repo.create(
            organization_id=organization_id,
            supplier_id=supplier_id,
            order_number=order_number,
            status=PurchaseOrderStatus.DRAFT,
            order_type=order_type,
            expected_delivery_date=expected_delivery_date,
            currency=currency,
            shipping_address=shipping_address,
            billing_address=billing_address,
            shipping_method=shipping_method,
            payment_terms=payment_terms,
            notes=notes,
            created_by=actor_id,
            metadata_=metadata_,
        )

        for item_data in items:
            order_item = PurchaseOrderItem.create(
                order_id=order.id,
                product_id=item_data["product_id"],
                variant_id=item_data.get("variant_id"),
                quantity=int(item_data["quantity"]),
                unit_price=Decimal(str(item_data["unit_price"])),
                discount_type=item_data.get("discount_type"),
                discount_value=Decimal(str(item_data["discount_value"])) if item_data.get("discount_value") else None,
                tax_rate=Decimal(str(item_data["tax_rate"])) if item_data.get("tax_rate") else None,
                metadata_=item_data.get("metadata_"),
            )
            order_item.calculate_totals()
            self._session.add(order_item)

        order.calculate_totals()
        await self._session.flush()

        logger.info(
            "purchase_order_created",
            order_id=str(order.id),
            organization_id=str(organization_id),
            supplier_id=str(supplier_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return order

    async def get_order(
        self,
        order_id: UUID,
        organization_id: UUID,
    ) -> PurchaseOrder:
        """Get an order by ID within tenant boundaries."""
        return await self._order_repo.get_by_id_or_raise(order_id, organization_id)

    async def get_order_details(
        self,
        order_id: UUID,
        organization_id: UUID,
    ) -> PurchaseOrder:
        """Get full purchase order detail object."""
        return await self.get_order(order_id, organization_id)

    async def get_orders(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[PurchaseOrder], int]:
        """Get purchase orders with filters scoped to organization."""
        return await self._order_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def update_order(
        self,
        order_id: UUID,
        organization_id: UUID,
        update_data: dict[str, Any],
    ) -> PurchaseOrder:
        """Update a purchase order safely."""
        order = await self.get_order(order_id, organization_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Cannot update a {order.status} order")

        updated_order = await self._order_repo.update(order, **update_data)
        await self._session.flush()
        return updated_order

    async def approve_order(
        self,
        order_id: UUID,
        organization_id: UUID,
        approved_by: UUID,
    ) -> PurchaseOrder:
        """Approve a purchase order."""
        order = await self.get_order(order_id, organization_id)

        if order.status not in [PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.PENDING_APPROVAL]:
            raise ValidationError(f"Cannot approve order with status {order.status}")

        order.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_order_approved",
            order_id=str(order.id),
            organization_id=str(organization_id),
            approved_by=str(approved_by),
        )

        return order

    async def send_order(self, order_id: UUID, organization_id: UUID) -> PurchaseOrder:
        """Mark order as sent to supplier."""
        order = await self.get_order(order_id, organization_id)
        if order.status != PurchaseOrderStatus.APPROVED:
            raise ValidationError(f"Cannot send order with status {order.status}")

        order.send()
        await self._session.flush()
        return order

    async def acknowledge_order(self, order_id: UUID, organization_id: UUID) -> PurchaseOrder:
        """Mark order as acknowledged by supplier."""
        order = await self.get_order(order_id, organization_id)
        if order.status != PurchaseOrderStatus.SENT:
            raise ValidationError(f"Cannot acknowledge order with status {order.status}")

        order.acknowledge()
        await self._session.flush()
        return order

    async def cancel_order(self, order_id: UUID, organization_id: UUID) -> PurchaseOrder:
        """Cancel a purchase order."""
        order = await self.get_order(order_id, organization_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Order is already {order.status}")

        if order.status in [PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.PARTIALLY_RECEIVED]:
            raise ValidationError("Cannot cancel an order that has been received")

        order.cancel()
        await self._session.flush()
        return order

    # ===== Goods Receipt Operations =====

    async def create_receipt(
        self,
        order_id: UUID,
        organization_id: UUID,
        warehouse_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        receipt_date: Optional[datetime] = None,
        notes: Optional[str] = None,
        metadata_: Optional[dict[str, Any]] = None,
    ) -> GoodsReceipt:
        """Create a goods receipt and increment inventory stock balances."""
        order = await self.get_order(order_id, organization_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Cannot receive a {order.status} order")

        await self._warehouse_repo.get_by_id_and_org_or_raise(warehouse_id, organization_id)

        receipt_number = self._generate_receipt_number()

        receipt = await self._receipt_repo.create(
            organization_id=organization_id,
            order_id=order.id,
            warehouse_id=warehouse_id,
            receipt_number=receipt_number,
            notes=notes,
            receipt_date=receipt_date or utc_now(),
            metadata_=metadata_,
        )

        for item_data in items:
            order_item = next((i for i in order.items if i.id == item_data["order_item_id"]), None)
            if not order_item:
                raise ResourceNotFoundError("OrderItem", str(item_data["order_item_id"]))

            qty = int(item_data["quantity"])
            if qty > order_item.remaining_to_receive():
                raise ValidationError(
                    f"Quantity {qty} exceeds remaining quantity ({order_item.remaining_to_receive()}) for item {order_item.product_id}"
                )

            unit_price = Decimal(str(item_data.get("unit_price", order_item.unit_price)))

            receipt_item = GoodsReceiptItem.create(
                receipt_id=receipt.id,
                order_item_id=order_item.id,
                product_id=order_item.product_id,
                variant_id=order_item.variant_id,
                quantity=qty,
                unit_price=unit_price,
                notes=item_data.get("notes"),
                metadata_=item_data.get("metadata_"),
            )
            self._session.add(receipt_item)

            order_item.quantity_received += qty

            balance = await self._stock_balance_repo.get_or_create(
                organization_id=organization_id,
                warehouse_id=warehouse_id,
                product_id=order_item.product_id,
                variant_id=order_item.variant_id,
            )
            balance.add_stock(qty)

        if order.is_fully_received():
            order.receive(actor_id)
        else:
            order.status = PurchaseOrderStatus.PARTIALLY_RECEIVED

        receipt.complete(actor_id)
        await self._session.flush()

        logger.info(
            "goods_receipt_created",
            receipt_id=str(receipt.id),
            order_id=str(order.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return receipt

    async def get_receipt(
        self,
        receipt_id: UUID,
        organization_id: UUID,
    ) -> GoodsReceipt:
        """Get goods receipt by ID ensuring tenant context."""
        return await self._receipt_repo.get_by_id_or_raise(receipt_id, organization_id)

    async def get_receipts(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[GoodsReceipt], int]:
        """Get receipts list for organization."""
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
        organization_id: UUID,
        reason: str,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        return_date: Optional[datetime] = None,
        notes: Optional[str] = None,
        metadata_: Optional[dict[str, Any]] = None,
    ) -> PurchaseReturn:
        """Create purchase return and safely deduct inventory."""
        order = await self.get_order(order_id, organization_id)

        if order.status in [PurchaseOrderStatus.CANCELLED, PurchaseOrderStatus.CLOSED]:
            raise ValidationError(f"Cannot return items for a {order.status} order")

        return_number = self._generate_return_number()

        return_ = await self._return_repo.create(
            organization_id=organization_id,
            order_id=order.id,
            supplier_id=order.supplier_id,
            return_number=return_number,
            reason=reason,
            status=ReturnStatus.PENDING,
            created_by=actor_id,
            return_date=return_date or utc_now(),
            notes=notes,
            metadata_=metadata_,
        )

        receipts = await self._receipt_repo.get_by_order(order.id)
        primary_warehouse_id = receipts[0].warehouse_id if receipts else None

        for item_data in items:
            order_item = next((i for i in order.items if i.id == item_data["order_item_id"]), None)
            if not order_item:
                raise ResourceNotFoundError("OrderItem", str(item_data["order_item_id"]))

            qty = int(item_data["quantity"])
            if (order_item.quantity_returned + qty) > order_item.quantity_received:
                raise ValidationError(
                    f"Return quantity ({qty}) exceeds available received quantity for item {order_item.product_id}"
                )

            unit_price = Decimal(str(item_data.get("unit_price", order_item.unit_price)))

            return_item = PurchaseReturnItem.create(
                return_id=return_.id,
                order_item_id=order_item.id,
                product_id=order_item.product_id,
                variant_id=order_item.variant_id,
                quantity=qty,
                unit_price=unit_price,
                reason=item_data.get("reason"),
                metadata_=item_data.get("metadata_"),
            )
            self._session.add(return_item)

            order_item.quantity_returned += qty

            if primary_warehouse_id:
                balance = await self._stock_balance_repo.get_by_warehouse_product(
                    warehouse_id=primary_warehouse_id,
                    product_id=order_item.product_id,
                    variant_id=order_item.variant_id,
                )
                if balance:
                    balance.remove_stock(qty)

        await self._session.flush()

        logger.info(
            "purchase_return_created",
            return_id=str(return_.id),
            order_id=str(order.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return return_

    async def get_returns(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[PurchaseReturn], int]:
        """Get purchase returns list for organization."""
        return await self._return_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def approve_return(
        self,
        return_id: UUID,
        organization_id: UUID,
        approved_by: UUID,
    ) -> PurchaseReturn:
        """Approve a purchase return."""
        return_ = await self._return_repo.get_by_id_or_raise(return_id, organization_id)

        if return_.status != ReturnStatus.PENDING:
            raise ValidationError(f"Cannot approve return with status {return_.status}")

        return_.approve(approved_by)
        await self._session.flush()

        logger.info(
            "purchase_return_approved",
            return_id=str(return_.id),
            organization_id=str(organization_id),
            approved_by=str(approved_by),
        )

        return return_

    async def mark_return_credited(
        self,
        return_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> PurchaseReturn:
        """Mark a purchase return as credited."""
        return_ = await self._return_repo.get_by_id_or_raise(return_id, organization_id)

        if return_.status != ReturnStatus.APPROVED:
            raise ValidationError(f"Cannot credit return with status {return_.status}")

        return_.mark_credited()
        await self._session.flush()

        logger.info(
            "purchase_return_credited",
            return_id=str(return_.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return return_

    # ===== Summary Operations =====

    async def get_purchase_summary(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get purchase summary metrics scoped to organization."""
        _, total_requisitions = await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            limit=1,
        )

        order_summary = await self._order_repo.get_purchase_summary(organization_id)

        _, pending_req_count = await self._requisition_repo.get_by_organization(
            organization_id=organization_id,
            status=RequisitionStatus.PENDING_APPROVAL,
            limit=1,
        )
        _, pending_order_count = await self._order_repo.get_by_organization(
            organization_id=organization_id,
            status=PurchaseOrderStatus.PENDING_APPROVAL,
            limit=1,
        )

        approved_orders, _ = await self._order_repo.get_by_organization(
            organization_id=organization_id,
            status=PurchaseOrderStatus.APPROVED,
            limit=500,
        )
        now_utc = utc_now()
        overdue_count = len([
            o for o in approved_orders
            if o.expected_delivery_date and (
                o.expected_delivery_date
            ) < now_utc
        ])

        return {
            "total_requisitions": total_requisitions,
            "total_orders": order_summary["total_orders"],
            "total_purchase_value": order_summary["total_purchase_value"],
            "pending_approvals": pending_req_count + pending_order_count,
            "overdue_orders": overdue_count,
            "by_status": order_summary["by_status"],
        }

    async def _validate_catalog_item(
        self,
        organization_id: UUID,
        product_id: UUID,
        variant_id: UUID | None = None,
    ) -> None:
        """Validate product and optional variant ownership within the purchasing tenant."""
        await self._product_repo.get_by_id_or_raise(product_id, organization_id)
        if variant_id is None:
            return

        variant = await self._variant_repo.get_by_id_or_raise(variant_id, organization_id)
        if variant.product_id != product_id:
            raise ValidationError("Product variant does not belong to the specified product")

    def _validate_unique_order_item_lines(self, items: list[dict[str, Any]]) -> None:
        """Reject duplicate product/variant lines before mutating quantities or stock."""
        seen: set[tuple[UUID, UUID | None]] = set()
        for item in items:
            key = (item["product_id"], item.get("variant_id"))
            if key in seen:
                raise ValidationError("Duplicate product/variant lines are not allowed")
            seen.add(key)
