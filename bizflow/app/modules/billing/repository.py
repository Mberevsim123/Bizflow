"""Billing module repository layer.

Provides data access operations for billing entities with optimized queries.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.billing.models import (
    SubscriptionPlan,
    Subscription,
    SubscriptionUsage,
    BillingInvoice,
    Payment,
)
from app.modules.billing.enums import (
    SubscriptionStatus,
    InvoiceStatus,
    PaymentStatus,
)

logger = get_logger(__name__)


class SubscriptionPlanRepository:
    """Repository for SubscriptionPlan database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> SubscriptionPlan:
        """Create a new subscription plan."""
        plan = SubscriptionPlan.create(**kwargs)
        self._session.add(plan)
        await self._session.flush()
        logger.info("subscription_plan_created", plan_id=str(plan.id))
        return plan

    async def get_by_id(
        self,
        plan_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SubscriptionPlan]:
        """Get a plan by ID with optional tenant scope."""
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.id == plan_id)
        if organization_id:
            stmt = stmt.where(SubscriptionPlan.organization_id == organization_id)
        stmt = stmt.options(selectinload(SubscriptionPlan.plan_features))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        plan_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> SubscriptionPlan:
        """Get a plan by ID or raise ResourceNotFoundError."""
        plan = await self.get_by_id(plan_id, organization_id)
        if plan is None:
            raise ResourceNotFoundError("SubscriptionPlan", str(plan_id))
        return plan

    async def get_by_slug(
        self,
        slug: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SubscriptionPlan]:
        """Get a plan by slug with optional tenant scope."""
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.slug == slug)
        if organization_id:
            stmt = stmt.where(SubscriptionPlan.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_default(self, organization_id: UUID) -> Optional[SubscriptionPlan]:
        """Get the default plan for an organization."""
        stmt = select(SubscriptionPlan).where(
            SubscriptionPlan.organization_id == organization_id,
            SubscriptionPlan.is_default.is_(True),
            SubscriptionPlan.is_active.is_(True),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        is_active: Optional[bool] = None,
        include_inactive: bool = False,
    ) -> Tuple[list[SubscriptionPlan], int]:
        """Get plans for an organization with filters."""
        conditions = [SubscriptionPlan.organization_id == organization_id]

        if is_active is not None:
            conditions.append(SubscriptionPlan.is_active == is_active)
        elif not include_inactive:
            conditions.append(SubscriptionPlan.is_active.is_(True))

        count_stmt = select(func.count()).select_from(SubscriptionPlan).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(SubscriptionPlan)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(SubscriptionPlan.price)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, plan: SubscriptionPlan, **kwargs: Any) -> SubscriptionPlan:
        """Update a plan."""
        for key, value in kwargs.items():
            if hasattr(plan, key):
                setattr(plan, key, value)
        await self._session.flush()
        logger.info("subscription_plan_updated", plan_id=str(plan.id))
        return plan

    async def delete(self, plan: SubscriptionPlan) -> None:
        """Delete a plan."""
        await self._session.delete(plan)
        await self._session.flush()
        logger.info("subscription_plan_deleted", plan_id=str(plan.id))


class SubscriptionRepository:
    """Repository for Subscription database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Subscription:
        """Create a new subscription."""
        subscription = Subscription.create(**kwargs)
        self._session.add(subscription)
        await self._session.flush()
        logger.info("subscription_created", subscription_id=str(subscription.id))
        return subscription

    async def get_by_id(
        self,
        subscription_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Subscription]:
        """Get a subscription by ID with optional tenant scope."""
        stmt = select(Subscription).where(Subscription.id == subscription_id)
        if organization_id:
            stmt = stmt.where(Subscription.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Subscription.plan),
            selectinload(Subscription.customer),
            selectinload(Subscription.usage),
            selectinload(Subscription.invoices),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        subscription_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Subscription:
        """Get a subscription by ID or raise ResourceNotFoundError."""
        subscription = await self.get_by_id(subscription_id, organization_id)
        if subscription is None:
            raise ResourceNotFoundError("Subscription", str(subscription_id))
        return subscription

    async def get_by_customer(
        self,
        organization_id: UUID,
        customer_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[Subscription], int]:
        """Get subscriptions for a customer."""
        conditions = [Subscription.organization_id == organization_id, Subscription.customer_id == customer_id]

        count_stmt = select(func.count()).select_from(Subscription).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Subscription)
            .where(and_(*conditions))
            .options(selectinload(Subscription.plan))
            .offset(offset)
            .limit(limit)
            .order_by(Subscription.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_active_by_customer(
        self,
        customer_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Subscription]:
        """Get active subscription for a customer with optional tenant scope."""
        stmt = select(Subscription).where(
            Subscription.customer_id == customer_id,
            Subscription.status.in_([
                SubscriptionStatus.ACTIVE,
                SubscriptionStatus.TRIALING,
            ]),
        )
        if organization_id:
            stmt = stmt.where(Subscription.organization_id == organization_id)
        stmt = stmt.order_by(Subscription.created_at.desc())
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[SubscriptionStatus] = None,
        customer_id: Optional[UUID] = None,
        plan_id: Optional[UUID] = None,
    ) -> Tuple[list[Subscription], int]:
        """Get subscriptions for an organization with filters."""
        conditions = [Subscription.organization_id == organization_id]

        if status:
            conditions.append(Subscription.status == status)
        if customer_id:
            conditions.append(Subscription.customer_id == customer_id)
        if plan_id:
            conditions.append(Subscription.plan_id == plan_id)

        count_stmt = select(func.count()).select_from(Subscription).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Subscription)
            .where(and_(*conditions))
            .options(
                selectinload(Subscription.plan),
                selectinload(Subscription.customer),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Subscription.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_expiring_soon(self, days: int = 7) -> list[Subscription]:
        """Get subscriptions expiring soon."""
        now = utc_now()
        cutoff = now + timedelta(days=days)
        stmt = select(Subscription).where(
            Subscription.status == SubscriptionStatus.ACTIVE,
            Subscription.end_date <= cutoff,
            Subscription.end_date >= now,
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_past_due(self) -> list[Subscription]:
        """Get past due subscriptions."""
        stmt = select(Subscription).where(
            Subscription.status == SubscriptionStatus.PAST_DUE,
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, subscription: Subscription, **kwargs: Any) -> Subscription:
        """Update a subscription."""
        for key, value in kwargs.items():
            if hasattr(subscription, key):
                setattr(subscription, key, value)
        await self._session.flush()
        logger.info("subscription_updated", subscription_id=str(subscription.id))
        return subscription

    async def cancel(self, subscription: Subscription) -> None:
        """Cancel a subscription."""
        subscription.cancel()
        await self._session.flush()
        logger.info("subscription_cancelled", subscription_id=str(subscription.id))


class SubscriptionUsageRepository:
    """Repository for SubscriptionUsage database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> SubscriptionUsage:
        """Create a new usage record."""
        usage = SubscriptionUsage.create(**kwargs)
        self._session.add(usage)
        await self._session.flush()
        return usage

    async def get_by_id(
        self,
        usage_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[SubscriptionUsage]:
        """Get a usage record by ID with optional subscription tenant scope."""
        stmt = select(SubscriptionUsage).where(SubscriptionUsage.id == usage_id)
        if organization_id:
            stmt = stmt.join(Subscription).where(Subscription.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_subscription_metric(
        self,
        subscription_id: UUID,
        metric: str,
        period_start: datetime,
        period_end: datetime,
    ) -> Optional[SubscriptionUsage]:
        """Get usage for a specific metric in a period."""
        stmt = select(SubscriptionUsage).where(
            SubscriptionUsage.subscription_id == subscription_id,
            SubscriptionUsage.metric == metric,
            SubscriptionUsage.period_start >= period_start,
            SubscriptionUsage.period_end <= period_end,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        subscription_id: UUID,
        metric: str,
        period_start: datetime,
        period_end: datetime,
        limit: Optional[float] = None,
        unit: str = "requests",
    ) -> SubscriptionUsage:
        """Get existing usage or create a new one."""
        usage = await self.get_by_subscription_metric(
            subscription_id=subscription_id,
            metric=metric,
            period_start=period_start,
            period_end=period_end,
        )
        if usage is None:
            usage = await self.create(
                subscription_id=subscription_id,
                metric=metric,
                period_start=period_start,
                period_end=period_end,
                limit=limit,
                unit=unit,
            )
        return usage

    async def increment_usage(
        self,
        subscription_id: UUID,
        metric: str,
        amount: float = 1,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
    ) -> SubscriptionUsage:
        """Increment usage for a metric."""
        if period_start is None:
            period_start = utc_now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if period_end is None:
            period_end = (period_start + timedelta(days=30)).replace(
                hour=23, minute=59, second=59, microsecond=999999
            )

        usage = await self.get_or_create(
            subscription_id=subscription_id,
            metric=metric,
            period_start=period_start,
            period_end=period_end,
        )
        usage.add_usage(amount)
        await self._session.flush()
        return usage

    async def get_by_subscription(
        self,
        subscription_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[SubscriptionUsage], int]:
        """Get all usage for a subscription."""
        conditions = [SubscriptionUsage.subscription_id == subscription_id]

        count_stmt = select(func.count()).select_from(SubscriptionUsage).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(SubscriptionUsage)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(SubscriptionUsage.metric)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total


class BillingInvoiceRepository:
    """Repository for BillingInvoice database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> BillingInvoice:
        """Create a new invoice."""
        invoice = BillingInvoice.create(**kwargs)
        self._session.add(invoice)
        await self._session.flush()
        logger.info("billing_invoice_created", invoice_id=str(invoice.id))
        return invoice

    async def get_by_id(
        self,
        invoice_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[BillingInvoice]:
        """Get an invoice by ID with optional tenant scope."""
        stmt = select(BillingInvoice).where(BillingInvoice.id == invoice_id)
        if organization_id:
            stmt = stmt.where(BillingInvoice.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(BillingInvoice.items),
            selectinload(BillingInvoice.customer),
            selectinload(BillingInvoice.subscription),
            selectinload(BillingInvoice.payments),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        invoice_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> BillingInvoice:
        """Get an invoice by ID or raise ResourceNotFoundError."""
        invoice = await self.get_by_id(invoice_id, organization_id)
        if invoice is None:
            raise ResourceNotFoundError("BillingInvoice", str(invoice_id))
        return invoice

    async def get_by_number(
        self,
        invoice_number: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[BillingInvoice]:
        """Get an invoice by number with optional tenant scope."""
        stmt = select(BillingInvoice).where(
            BillingInvoice.invoice_number == invoice_number
        )
        if organization_id:
            stmt = stmt.where(BillingInvoice.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_customer(
        self,
        organization_id: UUID,
        customer_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_paid: bool = False,
    ) -> Tuple[list[BillingInvoice], int]:
        """Get invoices for a customer."""
        conditions = [BillingInvoice.organization_id == organization_id, BillingInvoice.customer_id == customer_id]
        if not include_paid:
            conditions.append(BillingInvoice.status != InvoiceStatus.PAID)

        count_stmt = select(func.count()).select_from(BillingInvoice).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(BillingInvoice)
            .where(and_(*conditions))
            .options(selectinload(BillingInvoice.items))
            .offset(offset)
            .limit(limit)
            .order_by(BillingInvoice.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[InvoiceStatus] = None,
        customer_id: Optional[UUID] = None,
        subscription_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[BillingInvoice], int]:
        """Get invoices for an organization with filters."""
        conditions = [BillingInvoice.organization_id == organization_id]

        if status:
            conditions.append(BillingInvoice.status == status)
        if customer_id:
            conditions.append(BillingInvoice.customer_id == customer_id)
        if subscription_id:
            conditions.append(BillingInvoice.subscription_id == subscription_id)
        if start_date:
            conditions.append(BillingInvoice.invoice_date >= start_date)
        if end_date:
            conditions.append(BillingInvoice.invoice_date <= end_date)

        count_stmt = select(func.count()).select_from(BillingInvoice).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(BillingInvoice)
            .where(and_(*conditions))
            .options(
                selectinload(BillingInvoice.items),
                selectinload(BillingInvoice.customer),
                selectinload(BillingInvoice.subscription),
            )
            .offset(offset)
            .limit(limit)
            .order_by(BillingInvoice.invoice_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_overdue(self, organization_id: UUID) -> list[BillingInvoice]:
        """Get overdue invoices."""
        now = utc_now()
        stmt = select(BillingInvoice).where(
            BillingInvoice.organization_id == organization_id,
            BillingInvoice.due_date < now,
            BillingInvoice.status.in_([
                InvoiceStatus.SENT,
                InvoiceStatus.PARTIALLY_PAID,
            ]),
        ).order_by(BillingInvoice.due_date)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, invoice: BillingInvoice, **kwargs: Any) -> BillingInvoice:
        """Update an invoice."""
        for key, value in kwargs.items():
            if hasattr(invoice, key):
                setattr(invoice, key, value)
        await self._session.flush()
        logger.info("billing_invoice_updated", invoice_id=str(invoice.id))
        return invoice


class PaymentRepository:
    """Repository for Payment database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Payment:
        """Create a new payment."""
        payment = Payment.create(**kwargs)
        self._session.add(payment)
        await self._session.flush()
        logger.info("payment_created", payment_id=str(payment.id))
        return payment

    async def get_by_id(
        self,
        payment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Payment]:
        """Get a payment by ID with optional tenant scope."""
        stmt = select(Payment).where(Payment.id == payment_id)
        if organization_id:
            stmt = stmt.where(Payment.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Payment.customer),
            selectinload(Payment.invoice),
            selectinload(Payment.subscription),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        payment_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Payment:
        """Get a payment by ID or raise ResourceNotFoundError."""
        payment = await self.get_by_id(payment_id, organization_id)
        if payment is None:
            raise ResourceNotFoundError("Payment", str(payment_id))
        return payment

    async def get_by_invoice(
        self,
        invoice_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> list[Payment]:
        """Get payments for an invoice with optional tenant scope."""
        stmt = select(Payment).where(
            Payment.invoice_id == invoice_id,
        )
        if organization_id:
            stmt = stmt.where(Payment.organization_id == organization_id)
        stmt = stmt.order_by(Payment.payment_date.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_transaction_id(
        self,
        transaction_id: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Payment]:
        """Get a payment by external transaction ID with optional tenant scope."""
        stmt = select(Payment).where(Payment.transaction_id == transaction_id)
        if organization_id:
            stmt = stmt.where(Payment.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Payment.customer),
            selectinload(Payment.invoice),
            selectinload(Payment.subscription),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PaymentStatus] = None,
        customer_id: Optional[UUID] = None,
        invoice_id: Optional[UUID] = None,
        subscription_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[Payment], int]:
        """Get payments for an organization with filters."""
        conditions = [Payment.organization_id == organization_id]

        if status:
            conditions.append(Payment.status == status)
        if customer_id:
            conditions.append(Payment.customer_id == customer_id)
        if invoice_id:
            conditions.append(Payment.invoice_id == invoice_id)
        if subscription_id:
            conditions.append(Payment.subscription_id == subscription_id)
        if start_date:
            conditions.append(Payment.payment_date >= start_date)
        if end_date:
            conditions.append(Payment.payment_date <= end_date)

        count_stmt = select(func.count()).select_from(Payment).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Payment)
            .where(and_(*conditions))
            .options(
                selectinload(Payment.customer),
                selectinload(Payment.invoice),
                selectinload(Payment.subscription),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Payment.payment_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total
