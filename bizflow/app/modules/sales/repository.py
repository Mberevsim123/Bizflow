"""Sales module repository layer.

Provides data access operations for sales entities with optimized queries.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import InvoiceStatus, SalesOrderStatus
from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.sales.models import (
    SalesOrder,
    SalesOrderItem,
    SalesQuotation,
    SalesQuotationItem,
    Invoice,
    InvoiceItem,
    OrderFulfillment,
    FulfillmentItem,
)
from app.common.enums import SalesQuotationStatus, FulfillmentStatus

logger = get_logger(__name__)


class SalesQuotationRepository:
    """Repository for SalesQuotation database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> SalesQuotation:
        """Create a new sales quotation."""
        quotation = SalesQuotation.create(**kwargs)
        self._session.add(quotation)
        await self._session.flush()
        logger.info("sales_quotation_created", quotation_id=str(quotation.id))
        return quotation

    async def get_by_id(
        self,
        quotation_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SalesQuotation]:
        """Get a quotation by ID with optional tenant scope."""
        stmt = select(SalesQuotation).where(SalesQuotation.id == quotation_id)
        if organization_id:
            stmt = stmt.where(SalesQuotation.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(SalesQuotation.customer),
            selectinload(SalesQuotation.items).selectinload(SalesQuotationItem.product),
            selectinload(SalesQuotation.items).selectinload(SalesQuotationItem.variant),
            selectinload(SalesQuotation.created_by_user),
            selectinload(SalesQuotation.approved_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        quotation_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> SalesQuotation:
        """Get a quotation by ID or raise ResourceNotFoundError."""
        quotation = await self.get_by_id(quotation_id, organization_id)
        if quotation is None:
            raise ResourceNotFoundError("SalesQuotation", str(quotation_id))
        return quotation

    async def get_by_number(
        self,
        quotation_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SalesQuotation]:
        """Get a quotation by number with optional tenant scope."""
        stmt = select(SalesQuotation).where(
            SalesQuotation.quotation_number == quotation_number
        )
        if organization_id:
            stmt = stmt.where(SalesQuotation.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[SalesQuotationStatus] = None,
        customer_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[SalesQuotation], int]:
        """Get quotations for an organization with filters."""
        from app.modules.crm.models import Customer

        conditions = [SalesQuotation.organization_id == organization_id]

        if status:
            conditions.append(SalesQuotation.status == status)
        if customer_id:
            conditions.append(SalesQuotation.customer_id == customer_id)
        if start_date:
            conditions.append(SalesQuotation.created_at >= start_date)
        if end_date:
            conditions.append(SalesQuotation.created_at <= end_date)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    SalesQuotation.quotation_number.ilike(search_term),
                    SalesQuotation.customer.has(
                        Customer.display_name.ilike(search_term)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(SalesQuotation).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(SalesQuotation)
            .where(and_(*conditions))
            .options(
                selectinload(SalesQuotation.customer),
                selectinload(SalesQuotation.items).selectinload(SalesQuotationItem.product),
                selectinload(SalesQuotation.created_by_user),
                selectinload(SalesQuotation.approved_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(SalesQuotation.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, quotation: SalesQuotation, **kwargs: Any) -> SalesQuotation:
        """Update a quotation."""
        for key, value in kwargs.items():
            if hasattr(quotation, key):
                setattr(quotation, key, value)
        await self._session.flush()
        logger.info("sales_quotation_updated", quotation_id=str(quotation.id))
        return quotation


class SalesOrderRepository:
    """Repository for SalesOrder database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> SalesOrder:
        """Create a new sales order."""
        order = SalesOrder.create(**kwargs)
        self._session.add(order)
        await self._session.flush()
        logger.info("sales_order_created", order_id=str(order.id))
        return order

    async def get_by_id(
        self,
        order_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SalesOrder]:
        """Get an order by ID with optional tenant scope."""
        stmt = select(SalesOrder).where(SalesOrder.id == order_id)
        if organization_id:
            stmt = stmt.where(SalesOrder.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(SalesOrder.customer),
            selectinload(SalesOrder.items).selectinload(SalesOrderItem.product),
            selectinload(SalesOrder.items).selectinload(SalesOrderItem.variant),
            selectinload(SalesOrder.invoices),
            selectinload(SalesOrder.fulfillments),
            selectinload(SalesOrder.created_by_user),
            selectinload(SalesOrder.approved_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        order_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> SalesOrder:
        """Get an order by ID or raise ResourceNotFoundError."""
        order = await self.get_by_id(order_id, organization_id)
        if order is None:
            raise ResourceNotFoundError("SalesOrder", str(order_id))
        return order

    async def get_by_number(
        self,
        order_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SalesOrder]:
        """Get an order by number with optional tenant scope."""
        stmt = select(SalesOrder).where(SalesOrder.order_number == order_number)
        if organization_id:
            stmt = stmt.where(SalesOrder.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[SalesOrderStatus] = None,
        customer_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[SalesOrder], int]:
        """Get orders for an organization with filters."""
        from app.modules.crm.models import Customer

        conditions = [SalesOrder.organization_id == organization_id]

        if status:
            conditions.append(SalesOrder.status == status)
        if customer_id:
            conditions.append(SalesOrder.customer_id == customer_id)
        if start_date:
            conditions.append(SalesOrder.order_date >= start_date)
        if end_date:
            conditions.append(SalesOrder.order_date <= end_date)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    SalesOrder.order_number.ilike(search_term),
                    SalesOrder.customer.has(
                        Customer.display_name.ilike(search_term)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(SalesOrder).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(SalesOrder)
            .where(and_(*conditions))
            .options(
                selectinload(SalesOrder.customer),
                selectinload(SalesOrder.items).selectinload(SalesOrderItem.product),
                selectinload(SalesOrder.invoices),
                selectinload(SalesOrder.fulfillments),
                selectinload(SalesOrder.created_by_user),
                selectinload(SalesOrder.approved_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(SalesOrder.order_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_customer(
        self,
        organization_id: UUID,
        customer_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[SalesOrder], int]:
        """Get orders for a customer."""
        conditions = [
            SalesOrder.organization_id == organization_id,
            SalesOrder.customer_id == customer_id,
            SalesOrder.status != SalesOrderStatus.CANCELLED,
        ]

        count_stmt = select(func.count()).select_from(SalesOrder).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(SalesOrder)
            .where(and_(*conditions))
            .options(
                selectinload(SalesOrder.items),
                selectinload(SalesOrder.invoices),
            )
            .offset(offset)
            .limit(limit)
            .order_by(SalesOrder.order_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_order_summary(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get order summary statistics."""
        # Total orders by status
        status_stmt = (
            select(
                SalesOrder.status,
                func.count().label("count"),
                func.sum(SalesOrder.total).label("total_value"),
            )
            .where(SalesOrder.organization_id == organization_id)
            .group_by(SalesOrder.status)
        )
        status_result = await self._session.execute(status_stmt)
        status_summary = [
            {"status": row[0].value if hasattr(row[0], 'value') else str(row[0]), "count": row[1], "total_value": float(row[2] or 0)}
            for row in status_result.all()
        ]

        # Total orders count
        count_stmt = select(func.count()).select_from(SalesOrder).where(
            SalesOrder.organization_id == organization_id
        )
        total_orders = await self._session.scalar(count_stmt) or 0

        # Total revenue
        revenue_stmt = select(func.sum(SalesOrder.total)).where(
            SalesOrder.organization_id == organization_id,
            SalesOrder.status.in_([
                SalesOrderStatus.DELIVERED,
                SalesOrderStatus.INVOICED,
            ]),
        )
        total_revenue = await self._session.scalar(revenue_stmt) or Decimal(0)

        return {
            "total_orders": total_orders,
            "total_revenue": float(total_revenue),
            "by_status": status_summary,
        }

    async def update(self, order: SalesOrder, **kwargs: Any) -> SalesOrder:
        """Update an order."""
        for key, value in kwargs.items():
            if hasattr(order, key):
                setattr(order, key, value)
        await self._session.flush()
        logger.info("sales_order_updated", order_id=str(order.id))
        return order


class InvoiceRepository:
    """Repository for Invoice database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Invoice:
        """Create a new invoice."""
        invoice = Invoice.create(**kwargs)
        self._session.add(invoice)
        await self._session.flush()
        logger.info("invoice_created", invoice_id=str(invoice.id))
        return invoice

    async def get_by_id(
        self,
        invoice_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Invoice]:
        """Get an invoice by ID with optional tenant scope."""
        stmt = select(Invoice).where(Invoice.id == invoice_id)
        if organization_id:
            stmt = stmt.where(Invoice.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Invoice.customer),
            selectinload(Invoice.order),
            selectinload(Invoice.items).selectinload(InvoiceItem.product),
            selectinload(Invoice.items).selectinload(InvoiceItem.variant),
            selectinload(Invoice.created_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        invoice_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Invoice:
        """Get an invoice by ID or raise ResourceNotFoundError."""
        invoice = await self.get_by_id(invoice_id, organization_id)
        if invoice is None:
            raise ResourceNotFoundError("Invoice", str(invoice_id))
        return invoice

    async def get_by_number(
        self,
        invoice_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Invoice]:
        """Get an invoice by number with optional tenant scope."""
        stmt = select(Invoice).where(Invoice.invoice_number == invoice_number)
        if organization_id:
            stmt = stmt.where(Invoice.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[InvoiceStatus] = None,
        customer_id: Optional[UUID] = None,
        order_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Invoice], int]:
        """Get invoices for an organization with filters."""
        from app.modules.crm.models import Customer

        conditions = [Invoice.organization_id == organization_id]

        if status:
            conditions.append(Invoice.status == status)
        if customer_id:
            conditions.append(Invoice.customer_id == customer_id)
        if order_id:
            conditions.append(Invoice.order_id == order_id)
        if start_date:
            conditions.append(Invoice.invoice_date >= start_date)
        if end_date:
            conditions.append(Invoice.invoice_date <= end_date)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Invoice.invoice_number.ilike(search_term),
                    Invoice.customer.has(
                        Customer.display_name.ilike(search_term)
                    ),
                )
            )

        count_stmt = select(func.count()).select_from(Invoice).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Invoice)
            .where(and_(*conditions))
            .options(
                selectinload(Invoice.customer),
                selectinload(Invoice.order),
                selectinload(Invoice.items).selectinload(InvoiceItem.product),
                selectinload(Invoice.created_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Invoice.invoice_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_customer(
        self,
        organization_id: UUID,
        customer_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_paid: bool = False,
    ) -> Tuple[list[Invoice], int]:
        """Get invoices for a customer."""
        conditions = [Invoice.organization_id == organization_id, Invoice.customer_id == customer_id]
        if not include_paid:
            conditions.append(Invoice.status != InvoiceStatus.PAID)

        count_stmt = select(func.count()).select_from(Invoice).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Invoice)
            .where(and_(*conditions))
            .options(selectinload(Invoice.items))
            .offset(offset)
            .limit(limit)
            .order_by(Invoice.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_overdue(self, organization_id: UUID) -> list[Invoice]:
        """Get overdue invoices."""
        now = utc_now()
        stmt = select(Invoice).where(
            Invoice.organization_id == organization_id,
            Invoice.due_date < now,
            Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID]),
        ).order_by(Invoice.due_date)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, invoice: Invoice, **kwargs: Any) -> Invoice:
        """Update an invoice."""
        for key, value in kwargs.items():
            if hasattr(invoice, key):
                setattr(invoice, key, value)
        await self._session.flush()
        logger.info("invoice_updated", invoice_id=str(invoice.id))
        return invoice


class OrderFulfillmentRepository:
    """Repository for OrderFulfillment database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> OrderFulfillment:
        """Create a new fulfillment."""
        fulfillment = OrderFulfillment.create(**kwargs)
        self._session.add(fulfillment)
        await self._session.flush()
        logger.info("order_fulfillment_created", fulfillment_id=str(fulfillment.id))
        return fulfillment

    async def get_by_id(
        self,
        fulfillment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[OrderFulfillment]:
        """Get a fulfillment by ID with optional tenant scope."""
        stmt = select(OrderFulfillment).where(OrderFulfillment.id == fulfillment_id)
        if organization_id:
            stmt = stmt.where(OrderFulfillment.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(OrderFulfillment.order),
            selectinload(OrderFulfillment.warehouse),
            selectinload(OrderFulfillment.items).selectinload(FulfillmentItem.product),
            selectinload(OrderFulfillment.items).selectinload(FulfillmentItem.variant),
            selectinload(OrderFulfillment.created_by_user),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        fulfillment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> OrderFulfillment:
        """Get a fulfillment by ID or raise ResourceNotFoundError."""
        fulfillment = await self.get_by_id(fulfillment_id, organization_id)
        if fulfillment is None:
            raise ResourceNotFoundError("OrderFulfillment", str(fulfillment_id))
        return fulfillment

    async def get_by_order(
        self,
        order_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[OrderFulfillment]:
        """Get all fulfillments for an order with optional tenant scope."""
        stmt = select(OrderFulfillment).where(
            OrderFulfillment.order_id == order_id,
        )
        if organization_id:
            stmt = stmt.where(OrderFulfillment.organization_id == organization_id)
        stmt = stmt.order_by(OrderFulfillment.created_at.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[FulfillmentStatus] = None,
        order_id: Optional[UUID] = None,
        warehouse_id: Optional[UUID] = None,
    ) -> Tuple[list[OrderFulfillment], int]:
        """Get fulfillments for an organization with filters."""
        conditions = [OrderFulfillment.organization_id == organization_id]

        if status:
            conditions.append(OrderFulfillment.status == status)
        if order_id:
            conditions.append(OrderFulfillment.order_id == order_id)
        if warehouse_id:
            conditions.append(OrderFulfillment.warehouse_id == warehouse_id)

        count_stmt = select(func.count()).select_from(OrderFulfillment).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(OrderFulfillment)
            .where(and_(*conditions))
            .options(
                selectinload(OrderFulfillment.order),
                selectinload(OrderFulfillment.warehouse),
                selectinload(OrderFulfillment.items).selectinload(FulfillmentItem.product),
                selectinload(OrderFulfillment.created_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(OrderFulfillment.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, fulfillment: OrderFulfillment, **kwargs: Any) -> OrderFulfillment:
        """Update a fulfillment."""
        for key, value in kwargs.items():
            if hasattr(fulfillment, key):
                setattr(fulfillment, key, value)
        await self._session.flush()
        logger.info("order_fulfillment_updated", fulfillment_id=str(fulfillment.id))
        return fulfillment
