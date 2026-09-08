"""Purchasing module repository layer.

Provides data access operations for purchasing entities with optimized queries.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.purchasing.models import (
    PurchaseRequisition,
    PurchaseRequisitionItem,
    PurchaseOrder,
    PurchaseOrderItem,
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseReturn,
    PurchaseReturnItem,
)
from app.common.enums import (
    RequisitionStatus,
    PurchaseOrderStatus,
    ReceiptStatus,
    ReturnStatus,
)

logger = get_logger(__name__)


class PurchaseRequisitionRepository:
    """Repository for PurchaseRequisition database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> PurchaseRequisition:
        """Create a new purchase requisition."""
        requisition = PurchaseRequisition.create(**kwargs)
        self._session.add(requisition)
        await self._session.flush()
        logger.info("purchase_requisition_created", requisition_id=str(requisition.id))
        return requisition

    async def get_by_id(
        self,
        requisition_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[PurchaseRequisition]:
        """Get a requisition by ID."""
        stmt = select(PurchaseRequisition).where(PurchaseRequisition.id == requisition_id)
        if organization_id is not None:
            stmt = stmt.where(PurchaseRequisition.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(PurchaseRequisition.items).selectinload(PurchaseRequisitionItem.product),
            selectinload(PurchaseRequisition.items).selectinload(PurchaseRequisitionItem.variant),
            selectinload(PurchaseRequisition.requested_by_user),
            selectinload(PurchaseRequisition.approved_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        requisition_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> PurchaseRequisition:
        """Get a requisition by ID or raise ResourceNotFoundError."""
        requisition = await self.get_by_id(requisition_id, organization_id)
        if requisition is None:
            raise ResourceNotFoundError("PurchaseRequisition", str(requisition_id))
        return requisition

    async def get_by_number(self, requisition_number: str) -> Optional[PurchaseRequisition]:
        """Get a requisition by number."""
        stmt = select(PurchaseRequisition).where(
            PurchaseRequisition.requisition_number == requisition_number
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[RequisitionStatus] = None,
        requested_by: Optional[UUID] = None,
        priority: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[PurchaseRequisition], int]:
        """Get requisitions for an organization with filters."""
        from app.modules.identity.models import User

        conditions = [PurchaseRequisition.organization_id == organization_id]

        if status:
            conditions.append(PurchaseRequisition.status == status)
        if requested_by:
            conditions.append(PurchaseRequisition.requested_by == requested_by)
        if priority:
            conditions.append(PurchaseRequisition.priority == priority)
        if start_date:
            conditions.append(PurchaseRequisition.created_at >= start_date)
        if end_date:
            conditions.append(PurchaseRequisition.created_at <= end_date)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    PurchaseRequisition.requisition_number.ilike(search_term),
                    PurchaseRequisition.title.ilike(search_term),
                    PurchaseRequisition.requested_by_user.has(
                        User.full_name.ilike(search_term)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(PurchaseRequisition).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PurchaseRequisition)
            .where(and_(*conditions))
            .options(
                selectinload(PurchaseRequisition.items).selectinload(PurchaseRequisitionItem.product),
                selectinload(PurchaseRequisition.requested_by_user),
                selectinload(PurchaseRequisition.approved_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(PurchaseRequisition.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, requisition: PurchaseRequisition, **kwargs: Any) -> PurchaseRequisition:
        """Update a requisition."""
        for key, value in kwargs.items():
            if hasattr(requisition, key):
                setattr(requisition, key, value)
        await self._session.flush()
        logger.info("purchase_requisition_updated", requisition_id=str(requisition.id))
        return requisition


class PurchaseOrderRepository:
    """Repository for PurchaseOrder database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> PurchaseOrder:
        """Create a new purchase order."""
        order = PurchaseOrder.create(**kwargs)
        self._session.add(order)
        await self._session.flush()
        logger.info("purchase_order_created", order_id=str(order.id))
        return order

    async def get_by_id(
        self,
        order_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[PurchaseOrder]:
        """Get an order by ID."""
        stmt = select(PurchaseOrder).where(PurchaseOrder.id == order_id)
        if organization_id is not None:
            stmt = stmt.where(PurchaseOrder.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.product),
            selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.variant),
            selectinload(PurchaseOrder.receipts),
            selectinload(PurchaseOrder.returns),
            selectinload(PurchaseOrder.created_by_user),
            selectinload(PurchaseOrder.approved_by_user),
            selectinload(PurchaseOrder.received_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        order_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> PurchaseOrder:
        """Get an order by ID or raise ResourceNotFoundError."""
        order = await self.get_by_id(order_id, organization_id)
        if order is None:
            raise ResourceNotFoundError("PurchaseOrder", str(order_id))
        return order

    async def get_by_number(self, order_number: str) -> Optional[PurchaseOrder]:
        """Get an order by number."""
        stmt = select(PurchaseOrder).where(PurchaseOrder.order_number == order_number)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PurchaseOrderStatus] = None,
        supplier_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[PurchaseOrder], int]:
        """Get orders for an organization with filters."""
        from app.modules.crm.models import Supplier

        conditions = [PurchaseOrder.organization_id == organization_id]

        if status:
            conditions.append(PurchaseOrder.status == status)
        if supplier_id:
            conditions.append(PurchaseOrder.supplier_id == supplier_id)
        if start_date:
            conditions.append(PurchaseOrder.order_date >= start_date)
        if end_date:
            conditions.append(PurchaseOrder.order_date <= end_date)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    PurchaseOrder.order_number.ilike(search_term),
                    PurchaseOrder.supplier.has(
                        Supplier.company_name.ilike(search_term)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(PurchaseOrder).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PurchaseOrder)
            .where(and_(*conditions))
            .options(
                selectinload(PurchaseOrder.supplier),
                selectinload(PurchaseOrder.items).selectinload(PurchaseOrderItem.product),
                selectinload(PurchaseOrder.receipts),
                selectinload(PurchaseOrder.created_by_user),
                selectinload(PurchaseOrder.approved_by_user),
                selectinload(PurchaseOrder.received_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(PurchaseOrder.order_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_supplier(
        self,
        supplier_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[PurchaseOrder], int]:
        """Get orders for a supplier."""
        conditions = [
            PurchaseOrder.supplier_id == supplier_id,
            PurchaseOrder.status != PurchaseOrderStatus.CANCELLED,
        ]

        count_stmt = select(func.count()).select_from(PurchaseOrder).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PurchaseOrder)
            .where(and_(*conditions))
            .options(
                selectinload(PurchaseOrder.items),
                selectinload(PurchaseOrder.receipts),
            )
            .offset(offset)
            .limit(limit)
            .order_by(PurchaseOrder.order_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_purchase_summary(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get purchase summary statistics."""
        # Total orders by status
        status_stmt = (
            select(
                PurchaseOrder.status,
                func.count().label("count"),
                func.sum(PurchaseOrder.total).label("total_value"),
            )
            .where(PurchaseOrder.organization_id == organization_id)
            .group_by(PurchaseOrder.status)
        )
        status_result = await self._session.execute(status_stmt)
        status_summary = [
            {
                "status": row[0].value if hasattr(row[0], 'value') else str(row[0]),
                "count": row[1],
                "total_value": float(row[2] or 0)
            }
            for row in status_result.all()
        ]

        # Total orders count
        count_stmt = select(func.count()).select_from(PurchaseOrder).where(
            PurchaseOrder.organization_id == organization_id
        )
        total_orders = await self._session.scalar(count_stmt) or 0

        # Total purchase value
        value_stmt = select(func.sum(PurchaseOrder.total)).where(
            PurchaseOrder.organization_id == organization_id,
            PurchaseOrder.status.in_([
                PurchaseOrderStatus.RECEIVED,
                PurchaseOrderStatus.CLOSED,
            ]),
        )
        total_value = await self._session.scalar(value_stmt) or Decimal(0)

        return {
            "total_orders": total_orders,
            "total_purchase_value": float(total_value),
            "by_status": status_summary,
        }

    async def update(self, order: PurchaseOrder, **kwargs: Any) -> PurchaseOrder:
        """Update an order."""
        for key, value in kwargs.items():
            if hasattr(order, key):
                setattr(order, key, value)
        await self._session.flush()
        logger.info("purchase_order_updated", order_id=str(order.id))
        return order


class GoodsReceiptRepository:
    """Repository for GoodsReceipt database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> GoodsReceipt:
        """Create a new goods receipt."""
        receipt = GoodsReceipt.create(**kwargs)
        self._session.add(receipt)
        await self._session.flush()
        logger.info("goods_receipt_created", receipt_id=str(receipt.id))
        return receipt

    async def get_by_id(
        self,
        receipt_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[GoodsReceipt]:
        """Get a receipt by ID."""
        stmt = select(GoodsReceipt).where(GoodsReceipt.id == receipt_id)
        if organization_id is not None:
            stmt = stmt.where(GoodsReceipt.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(GoodsReceipt.order),
            selectinload(GoodsReceipt.warehouse),
            selectinload(GoodsReceipt.items).selectinload(GoodsReceiptItem.product),
            selectinload(GoodsReceipt.items).selectinload(GoodsReceiptItem.variant),
            selectinload(GoodsReceipt.received_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        receipt_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> GoodsReceipt:
        """Get a receipt by ID or raise ResourceNotFoundError."""
        receipt = await self.get_by_id(receipt_id, organization_id)
        if receipt is None:
            raise ResourceNotFoundError("GoodsReceipt", str(receipt_id))
        return receipt

    async def get_by_number(self, receipt_number: str) -> Optional[GoodsReceipt]:
        """Get a receipt by number."""
        stmt = select(GoodsReceipt).where(GoodsReceipt.receipt_number == receipt_number)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order(self, order_id: UUID) -> list[GoodsReceipt]:
        """Get all receipts for an order."""
        stmt = select(GoodsReceipt).where(
            GoodsReceipt.order_id == order_id,
        ).order_by(GoodsReceipt.receipt_date.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ReceiptStatus] = None,
        order_id: Optional[UUID] = None,
        warehouse_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[GoodsReceipt], int]:
        """Get receipts for an organization with filters."""
        conditions = [GoodsReceipt.organization_id == organization_id]

        if status:
            conditions.append(GoodsReceipt.status == status)
        if order_id:
            conditions.append(GoodsReceipt.order_id == order_id)
        if warehouse_id:
            conditions.append(GoodsReceipt.warehouse_id == warehouse_id)
        if start_date:
            conditions.append(GoodsReceipt.receipt_date >= start_date)
        if end_date:
            conditions.append(GoodsReceipt.receipt_date <= end_date)

        count_stmt = select(func.count()).select_from(GoodsReceipt).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(GoodsReceipt)
            .where(and_(*conditions))
            .options(
                selectinload(GoodsReceipt.order),
                selectinload(GoodsReceipt.warehouse),
                selectinload(GoodsReceipt.items).selectinload(GoodsReceiptItem.product),
                selectinload(GoodsReceipt.received_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(GoodsReceipt.receipt_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, receipt: GoodsReceipt, **kwargs: Any) -> GoodsReceipt:
        """Update a receipt."""
        for key, value in kwargs.items():
            if hasattr(receipt, key):
                setattr(receipt, key, value)
        await self._session.flush()
        logger.info("goods_receipt_updated", receipt_id=str(receipt.id))
        return receipt


class PurchaseReturnRepository:
    """Repository for PurchaseReturn database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> PurchaseReturn:
        """Create a new purchase return."""
        return_ = PurchaseReturn.create(**kwargs)
        self._session.add(return_)
        await self._session.flush()
        logger.info("purchase_return_created", return_id=str(return_.id))
        return return_

    async def get_by_id(
        self,
        return_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[PurchaseReturn]:
        """Get a return by ID."""
        stmt = select(PurchaseReturn).where(PurchaseReturn.id == return_id)
        if organization_id is not None:
            stmt = stmt.where(PurchaseReturn.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(PurchaseReturn.order),
            selectinload(PurchaseReturn.supplier),
            selectinload(PurchaseReturn.items).selectinload(PurchaseReturnItem.product),
            selectinload(PurchaseReturn.items).selectinload(PurchaseReturnItem.variant),
            selectinload(PurchaseReturn.created_by_user),
            selectinload(PurchaseReturn.approved_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        return_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> PurchaseReturn:
        """Get a return by ID or raise ResourceNotFoundError."""
        return_ = await self.get_by_id(return_id, organization_id)
        if return_ is None:
            raise ResourceNotFoundError("PurchaseReturn", str(return_id))
        return return_

    async def get_by_number(self, return_number: str) -> Optional[PurchaseReturn]:
        """Get a return by number."""
        stmt = select(PurchaseReturn).where(PurchaseReturn.return_number == return_number)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order(self, order_id: UUID) -> list[PurchaseReturn]:
        """Get all returns for an order."""
        stmt = select(PurchaseReturn).where(
            PurchaseReturn.order_id == order_id,
        ).order_by(PurchaseReturn.return_date.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[ReturnStatus] = None,
        supplier_id: Optional[UUID] = None,
        order_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[PurchaseReturn], int]:
        """Get returns for an organization with filters."""
        conditions = [PurchaseReturn.organization_id == organization_id]

        if status:
            conditions.append(PurchaseReturn.status == status)
        if supplier_id:
            conditions.append(PurchaseReturn.supplier_id == supplier_id)
        if order_id:
            conditions.append(PurchaseReturn.order_id == order_id)
        if start_date:
            conditions.append(PurchaseReturn.return_date >= start_date)
        if end_date:
            conditions.append(PurchaseReturn.return_date <= end_date)

        count_stmt = select(func.count()).select_from(PurchaseReturn).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(PurchaseReturn)
            .where(and_(*conditions))
            .options(
                selectinload(PurchaseReturn.order),
                selectinload(PurchaseReturn.supplier),
                selectinload(PurchaseReturn.items).selectinload(PurchaseReturnItem.product),
                selectinload(PurchaseReturn.created_by_user),
                selectinload(PurchaseReturn.approved_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(PurchaseReturn.return_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, return_: PurchaseReturn, **kwargs: Any) -> PurchaseReturn:
        """Update a return."""
        for key, value in kwargs.items():
            if hasattr(return_, key):
                setattr(return_, key, value)
        await self._session.flush()
        logger.info("purchase_return_updated", return_id=str(return_.id))
        return return_
