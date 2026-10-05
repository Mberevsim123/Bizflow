"""Billing module business logic layer.

Implements billing operations with subscription management, usage tracking,
and invoice generation.
"""
from __future__ import annotations

import re
from datetime import timedelta
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.utils import utc_now
from app.modules.billing.enums import (
    InvoiceStatus,
    PaymentMethod,
    PaymentStatus,
    SubscriptionStatus,
)
from app.core.exceptions import (
    ConflictError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.billing.models import (
    BillingInvoice,
    BillingInvoiceItem,
    Payment,
    Subscription,
    SubscriptionPlan,
    SubscriptionUsage,
)
from app.modules.billing.repository import (
    BillingInvoiceRepository,
    PaymentRepository,
    SubscriptionPlanRepository,
    SubscriptionRepository,
    SubscriptionUsageRepository,
)
from app.modules.crm.repository import CustomerRepository
from app.modules.payments.enums import PaymentMethod as ExternalPaymentMethod, PaymentProviderCode, PaymentPurpose
from app.modules.payments.provider import ProviderCustomer
from app.modules.payments.service import PaymentService

logger = get_logger(__name__)

MAX_BILLING_QUERY_LIMIT = 1000


class BillingService:
    """Billing service handling subscriptions, plans, invoices, and payments."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize billing service."""
        self._session = session
        self._plan_repo = SubscriptionPlanRepository(session)
        self._subscription_repo = SubscriptionRepository(session)
        self._usage_repo = SubscriptionUsageRepository(session)
        self._invoice_repo = BillingInvoiceRepository(session)
        self._payment_repo = PaymentRepository(session)
        self._customer_repo = CustomerRepository(session)
        self._external_payment_service = PaymentService(session)

    # ===== Number Generation =====

    def _generate_invoice_number(self) -> str:
        """Generate a unique invoice number."""
        return f"INV-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_payment_number(self) -> str:
        """Generate a unique payment number."""
        return f"PAY-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_slug(self, name: str) -> str:
        """Generate a URL-friendly slug from a name."""
        slug = re.sub(r"-+", "-", re.sub(r"[^a-zA-Z0-9-]", "", name.strip().lower().replace(" ", "-"))).strip("-")
        return slug or "plan"

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        return max(1, min(limit, MAX_BILLING_QUERY_LIMIT))

    # ===== Plan Operations =====

    async def create_plan(
        self,
        organization_id: UUID,
        name: str,
        price: Decimal = Decimal(0),
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> SubscriptionPlan:
        """Create a new subscription plan."""
        slug = kwargs.get("slug") or self._generate_slug(name)

        # Domain Invariant: Slug uniqueness
        existing = await self._plan_repo.get_by_slug(slug, organization_id)
        if existing:
            raise ConflictError(f"Plan with slug '{slug}' already exists")

        # Domain Invariant: Handle default plan flag
        if kwargs.get("is_default"):
            default = await self._plan_repo.get_default(organization_id)
            if default:
                await self._plan_repo.update(default, is_default=False)

        plan = await self._plan_repo.create(
            organization_id=organization_id,
            name=name,
            slug=slug,
            price=price,
            **kwargs,
        )

        logger.info(
            "subscription_plan_created",
            plan_id=str(plan.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return plan

    async def get_plan(self, plan_id: UUID, organization_id: UUID) -> SubscriptionPlan:
        """Get a plan by ID within tenant boundaries."""
        return await self._plan_repo.get_by_id_or_raise(plan_id, organization_id)

    async def get_plans(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_inactive: bool = False,
    ) -> Tuple[list[SubscriptionPlan], int]:
        """Get plans with filters."""
        return await self._plan_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            include_inactive=include_inactive,
        )

    async def update_plan(
        self,
        plan_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> SubscriptionPlan:
        """Update a plan."""
        plan = await self._plan_repo.get_by_id_or_raise(plan_id, organization_id)

        if "slug" in kwargs and kwargs["slug"]:
            existing = await self._plan_repo.get_by_slug(kwargs["slug"], organization_id)
            if existing and existing.id != plan_id:
                raise ConflictError(f"Plan with slug '{kwargs['slug']}' already exists")

        if kwargs.get("is_default"):
            default = await self._plan_repo.get_default(plan.organization_id)
            if default and default.id != plan_id:
                await self._plan_repo.update(default, is_default=False)

        plan = await self._plan_repo.update(plan, **kwargs)

        logger.info(
            "subscription_plan_updated",
            plan_id=str(plan.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return plan

    async def delete_plan(
        self,
        plan_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> None:
        """Delete a plan."""
        plan = await self._plan_repo.get_by_id_or_raise(plan_id, organization_id)

        # Domain Invariant: Prevent deleting plan with active subscriptions
        subscriptions, _ = await self._subscription_repo.get_by_organization(
            organization_id=plan.organization_id,
            plan_id=plan_id,
            status=SubscriptionStatus.ACTIVE,
        )
        if subscriptions:
            raise ValidationError("Cannot delete plan with active subscriptions")

        await self._plan_repo.delete(plan)

        logger.info(
            "subscription_plan_deleted",
            plan_id=str(plan.id),
            actor_id=str(actor_id) if actor_id else None,
        )

    # ===== Subscription Operations =====

    async def create_subscription(
        self,
        organization_id: UUID,
        plan_id: UUID,
        customer_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Subscription:
        """Create a new subscription."""
        plan = await self._plan_repo.get_by_id_or_raise(plan_id, organization_id)

        if not plan.is_active:
            raise ValidationError("Plan is not active")

        await self._customer_repo.get_by_id_or_raise(customer_id, organization_id)

        # Domain Invariant: Check for existing active subscription
        existing = await self._subscription_repo.get_active_by_customer(customer_id, organization_id)
        if existing:
            raise ConflictError("Customer already has an active subscription")

        if plan.trial_days > 0:
            trial_end_date = (kwargs.get("start_date") or utc_now()) + timedelta(days=plan.trial_days)
            kwargs["trial_end_date"] = trial_end_date
            status = SubscriptionStatus.TRIALING
        else:
            status = SubscriptionStatus.ACTIVE

        start_date = kwargs.get("start_date") or utc_now()
        end_date = start_date + timedelta(days=plan.get_period_days())
        kwargs["end_date"] = end_date

        subscription = await self._subscription_repo.create(
            organization_id=organization_id,
            plan_id=plan_id,
            customer_id=customer_id,
            status=status,
            **kwargs,
        )

        logger.info(
            "subscription_created",
            subscription_id=str(subscription.id),
            customer_id=str(customer_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        await self._generate_subscription_invoice(subscription)

        return subscription

    async def get_subscription(
        self,
        subscription_id: UUID,
        organization_id: UUID,
    ) -> Subscription:
        """Get a subscription by ID within tenant boundaries."""
        return await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

    async def get_subscriptions(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Subscription], int]:
        """Get subscriptions with filters."""
        return await self._subscription_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            **filters,
        )

    async def update_subscription(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Subscription:
        """Update a subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        if "plan_id" in kwargs:
            plan = await self._plan_repo.get_by_id_or_raise(kwargs["plan_id"], organization_id)
            if not plan.is_active:
                raise ValidationError("Plan is not active")

        subscription = await self._subscription_repo.update(subscription, **kwargs)

        logger.info(
            "subscription_updated",
            subscription_id=str(subscription.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return subscription

    async def cancel_subscription(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> Subscription:
        """Cancel a subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        if not subscription.is_active() and not subscription.is_trialing():
            raise ValidationError(f"Cannot cancel subscription with status {subscription.status}")

        await self._subscription_repo.cancel(subscription)

        logger.info(
            "subscription_cancelled",
            subscription_id=str(subscription.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return subscription

    async def pause_subscription(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> Subscription:
        """Pause a subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        if not subscription.is_active():
            raise ValidationError(f"Cannot pause subscription with status {subscription.status}")

        subscription.pause()
        await self._session.flush()

        logger.info(
            "subscription_paused",
            subscription_id=str(subscription.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return subscription

    async def resume_subscription(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> Subscription:
        """Resume a paused subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        if subscription.status != SubscriptionStatus.PAUSED:
            raise ValidationError(f"Cannot resume subscription with status {subscription.status}")

        subscription.resume()
        await self._session.flush()

        logger.info(
            "subscription_resumed",
            subscription_id=str(subscription.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return subscription

    # ===== Usage Operations =====

    async def track_usage(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        metric: str,
        amount: float = 1,
    ) -> SubscriptionUsage:
        """Track usage for a subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        if not subscription.is_active():
            raise ValidationError(f"Cannot track usage for subscription with status {subscription.status}")

        usage = await self._usage_repo.increment_usage(
            subscription_id=subscription_id,
            metric=metric,
            amount=amount,
        )

        if usage.is_exceeded():
            logger.warning(
                "usage_limit_exceeded",
                subscription_id=str(subscription_id),
                metric=metric,
                value=usage.value,
                limit=usage.limit,
            )

        return usage

    async def get_usage(
        self,
        subscription_id: UUID,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[SubscriptionUsage], int]:
        """Get usage for a subscription."""
        await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        return await self._usage_repo.get_by_subscription(
            subscription_id=subscription_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
        )

    async def get_usage_limits(
        self,
        subscription_id: UUID,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        """Get usage limits for a subscription."""
        subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)

        plan = await self._plan_repo.get_by_id(subscription.plan_id, organization_id)
        if not plan:
            return []

        usage, _ = await self._usage_repo.get_by_subscription(subscription_id)

        limits = []
        for metric, limit in plan.limits.items():
            current = next((u for u in usage if u.metric == metric), None)
            limits.append({
                "metric": metric,
                "limit": limit,
                "current_usage": current.value if current else 0,
                "percentage_used": current.percentage_used() if current else 0,
                "is_exceeded": current.is_exceeded() if current else False,
                "unit": current.unit if current else "requests",
                "period_start": current.period_start if current else subscription.start_date,
                "period_end": current.period_end if current else (subscription.end_date or utc_now()),
            })

        return limits

    # ===== Invoice Operations =====

    async def _generate_subscription_invoice(
        self,
        subscription: Subscription,
    ) -> BillingInvoice:
        """Generate an invoice for a subscription."""
        plan = await self._plan_repo.get_by_id(subscription.plan_id, subscription.organization_id)

        amount = plan.price if plan else Decimal(0)

        if subscription.discount > 0:
            discount_factor = Decimal("1") - (Decimal(str(subscription.discount)) / Decimal("100"))
            amount = amount * discount_factor

        invoice_number = self._generate_invoice_number()

        invoice = await self._invoice_repo.create(
            organization_id=subscription.organization_id,
            customer_id=subscription.customer_id,
            subscription_id=subscription.id,
            invoice_number=invoice_number,
            due_date=utc_now() + timedelta(days=30),
            currency=subscription.currency,
            status=InvoiceStatus.SENT,
        )

        item = BillingInvoiceItem.create(
            invoice_id=invoice.id,
            description=f"Subscription: {plan.name if plan else 'Unknown Plan'}",
            quantity=1,
            unit_price=amount,
        )
        item.calculate_totals()
        self._session.add(item)

        invoice.calculate_totals()
        await self._session.flush()

        logger.info(
            "subscription_invoice_generated",
            invoice_id=str(invoice.id),
            subscription_id=str(subscription.id),
            amount=amount,
        )

        return invoice

    async def create_invoice(
        self,
        organization_id: UUID,
        customer_id: UUID,
        items: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> BillingInvoice:
        """Create a manual invoice."""
        await self._customer_repo.get_by_id_or_raise(customer_id, organization_id)

        subscription_id = kwargs.get("subscription_id")
        if subscription_id:
            subscription = await self._subscription_repo.get_by_id_or_raise(subscription_id, organization_id)
            if subscription.customer_id != customer_id:
                raise ValidationError("Subscription does not belong to the specified customer")

        invoice_number = self._generate_invoice_number()

        invoice = await self._invoice_repo.create(
            organization_id=organization_id,
            customer_id=customer_id,
            invoice_number=invoice_number,
            **kwargs,
        )

        for item_data in items:
            item = BillingInvoiceItem.create(
                invoice_id=invoice.id,
                description=item_data["description"],
                quantity=item_data.get("quantity", 1),
                unit_price=item_data["unit_price"],
                tax=item_data.get("tax", Decimal(0)),
                discount=item_data.get("discount", Decimal(0)),
                metadata_=item_data.get("metadata_"),
            )
            item.calculate_totals()
            self._session.add(item)

        invoice.calculate_totals()
        await self._session.flush()

        logger.info(
            "invoice_created",
            invoice_id=str(invoice.id),
            customer_id=str(customer_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return invoice

    async def get_invoice(
        self,
        invoice_id: UUID,
        organization_id: UUID,
    ) -> BillingInvoice:
        """Get an invoice by ID within tenant boundaries."""
        return await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)

    async def get_invoices(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[BillingInvoice], int]:
        """Get invoices with filters."""
        return await self._invoice_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            **filters,
        )

    async def send_invoice(
        self,
        invoice_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> BillingInvoice:
        """Send an invoice."""
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)

        if invoice.status not in [InvoiceStatus.DRAFT, InvoiceStatus.SENT]:
            raise ValidationError(f"Cannot send invoice with status {invoice.status}")

        invoice.send()
        await self._session.flush()

        logger.info(
            "invoice_sent",
            invoice_id=str(invoice.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return invoice

    # ===== Payment Operations =====

    async def record_payment(
        self,
        invoice_id: UUID,
        organization_id: UUID,
        amount: Decimal,
        method: PaymentMethod = PaymentMethod.CREDIT_CARD,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Payment:
        """Record a payment against an invoice."""
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)

        if invoice.status == InvoiceStatus.PAID:
            raise ConflictError("Invoice is already paid")

        if invoice.status == InvoiceStatus.CANCELLED:
            raise ValidationError("Cannot pay a cancelled invoice")

        if amount > invoice.balance_due:
            raise ValidationError(f"Amount {amount} exceeds balance due {invoice.balance_due}")

        payment_number = self._generate_payment_number()

        payment = await self._payment_repo.create(
            organization_id=invoice.organization_id,
            customer_id=invoice.customer_id,
            invoice_id=invoice.id,
            subscription_id=invoice.subscription_id,
            payment_number=payment_number,
            amount=amount,
            method=method,
            status=PaymentStatus.COMPLETED,
            payment_date=kwargs.get("payment_date") or utc_now(),
            transaction_id=kwargs.get("transaction_id"),
            notes=kwargs.get("notes"),
            metadata_=kwargs.get("metadata_"),
        )

        invoice.record_payment(amount)
        await self._session.flush()

        if invoice.subscription_id:
            subscription = await self._subscription_repo.get_by_id(invoice.subscription_id, organization_id)
            if subscription and invoice.status == InvoiceStatus.PAID:
                subscription.activate()

        logger.info(
            "payment_recorded",
            payment_id=str(payment.id),
            invoice_id=str(invoice.id),
            amount=amount,
            actor_id=str(actor_id) if actor_id else None,
        )

        return payment

    async def initialize_external_invoice_payment(
        self,
        *,
        invoice_id: UUID,
        organization_id: UUID,
        payment_method: ExternalPaymentMethod,
        provider: PaymentProviderCode | None = None,
        callback_url: str | None = None,
    ):
        """Create and initialize an external provider payment for an invoice."""
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)
        if invoice.status == InvoiceStatus.PAID:
            raise ConflictError("Invoice is already paid")
        if invoice.status == InvoiceStatus.CANCELLED:
            raise ValidationError("Cannot pay a cancelled invoice")
        if invoice.balance_due <= Decimal("0"):
            raise ConflictError("Invoice has no balance due")

        config = await self._external_payment_service.resolve_active_config(
            organization_id=organization_id,
            currency=invoice.currency,
            payment_method=payment_method,
            provider=provider,
        )
        transaction = await self._external_payment_service.create_transaction(
            organization_id=organization_id,
            user_id=None,
            subscription_id=invoice.subscription_id,
            billing_invoice_id=invoice.id,
            provider=PaymentProviderCode(config.provider),
            payment_method=payment_method,
            payment_purpose=PaymentPurpose.BIZFLOW_SUBSCRIPTION,
            amount=invoice.balance_due,
            currency=invoice.currency,
            metadata_={
                "source": "billing",
                "invoice_number": invoice.invoice_number,
                "customer_id": str(invoice.customer_id),
            },
        )
        initialization = await self._external_payment_service.initialize_provider_payment(
            transaction_id=transaction.id,
            organization_id=organization_id,
            customer=ProviderCustomer(
                email=getattr(invoice.customer, "email", None),
                name=getattr(invoice.customer, "display_name", None) or getattr(invoice.customer, "name", None),
                phone=getattr(invoice.customer, "phone", None),
            ),
            callback_url=callback_url,
        )
        transaction = await self._external_payment_service.get_transaction(transaction.id, organization_id)
        return invoice, transaction, initialization

    async def verify_external_invoice_payment(
        self,
        *,
        invoice_id: UUID,
        transaction_id: UUID,
        organization_id: UUID,
    ):
        """Verify an external invoice payment and apply billing records once."""
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)
        transaction = await self._external_payment_service.get_transaction(transaction_id, organization_id)
        if transaction.billing_invoice_id != invoice.id:
            raise ValidationError("Payment transaction does not belong to this invoice")
        verification = await self._external_payment_service.verify_provider_payment(transaction_id, organization_id)
        invoice = await self._invoice_repo.get_by_id_or_raise(invoice_id, organization_id)
        transaction = await self._external_payment_service.get_transaction(transaction_id, organization_id)
        return invoice, transaction, verification

    async def apply_external_payment_transaction(self, transaction) -> None:
        """Apply a successful external payment transaction to billing once."""
        if transaction.payment_purpose != PaymentPurpose.BIZFLOW_SUBSCRIPTION.value:
            return
        if transaction.billing_invoice_id is None or transaction.organization_id is None:
            return
        existing = await self._payment_repo.get_by_transaction_id(str(transaction.id), transaction.organization_id)
        if existing is not None:
            return
        invoice = await self._invoice_repo.get_by_id(transaction.billing_invoice_id, transaction.organization_id)
        if invoice is None or invoice.balance_due <= Decimal("0"):
            return
        amount = min(transaction.amount, invoice.balance_due)
        method = (
            PaymentMethod.BANK_TRANSFER
            if transaction.payment_method == ExternalPaymentMethod.BANK_TRANSFER.value
            else PaymentMethod.CREDIT_CARD
        )
        await self.record_payment(
            invoice_id=invoice.id,
            organization_id=transaction.organization_id,
            amount=amount,
            method=method,
            transaction_id=str(transaction.id),
            notes="External provider payment",
            metadata_={
                "source": "external_payment",
                "provider": transaction.provider,
                "provider_reference": transaction.provider_reference,
                "internal_reference": transaction.internal_reference,
            },
        )

    async def get_payments(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Payment], int]:
        """Get payments with filters."""
        return await self._payment_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            **filters,
        )

    async def refund_payment(
        self,
        payment_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> Payment:
        """Refund a payment."""
        payment = await self._payment_repo.get_by_id_or_raise(payment_id, organization_id)

        if payment.status != PaymentStatus.COMPLETED:
            raise ValidationError(f"Cannot refund payment with status {payment.status}")

        payment.refund()
        await self._session.flush()

        if payment.invoice_id:
            invoice = await self._invoice_repo.get_by_id(payment.invoice_id, organization_id)
            if invoice:
                invoice.status = InvoiceStatus.REFUNDED
                await self._session.flush()

        logger.info(
            "payment_refunded",
            payment_id=str(payment.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return payment

    # ===== Subscription Lifecycle =====

    async def process_expiring_subscriptions(self) -> int:
        """Process expiring subscriptions."""
        expiring = await self._subscription_repo.get_expiring_soon()
        processed = 0

        for subscription in expiring:
            try:
                await self._generate_subscription_invoice(subscription)
                processed += 1
            except Exception as e:
                logger.error(
                    "subscription_renewal_failed",
                    subscription_id=str(subscription.id),
                    error=str(e),
                )

        return processed

    async def process_past_due_subscriptions(self) -> int:
        """Process past due subscriptions."""
        past_due = await self._subscription_repo.get_past_due()
        processed = 0

        for subscription in past_due:
            invoices, _ = await self._invoice_repo.get_by_organization(
                organization_id=subscription.organization_id,
                subscription_id=subscription.id,
                status=InvoiceStatus.OVERDUE,
            )

            if invoices:
                subscription.cancel()
                processed += 1

        await self._session.flush()
        return processed

    # ===== Summary =====

    async def get_summary(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get billing summary."""
        subscriptions, total = await self._subscription_repo.get_by_organization(
            organization_id=organization_id,
            limit=1000,
        )

        by_status = {}
        by_plan = {}
        total_revenue = Decimal(0)
        mrr = Decimal(0)
        arr = Decimal(0)

        for sub in subscriptions:
            status = sub.status.value
            by_status[status] = by_status.get(status, 0) + 1

            plan_name = sub.plan.name if sub.plan else "Unknown"
            plan_data = by_plan.get(plan_name, {"count": 0, "revenue": Decimal(0)})
            plan_data["count"] += 1
            by_plan[plan_name] = plan_data

            if sub.is_active():
                plan = await self._plan_repo.get_by_id(sub.plan_id, organization_id)
                price = plan.price if plan else Decimal(0)
                mrr += price
                arr += price * 12
                total_revenue += price
                plan_data["revenue"] += price

        active = sum(1 for s in subscriptions if s.is_active())
        trial = sum(1 for s in subscriptions if s.is_trialing())
        cancelled = sum(1 for s in subscriptions if s.is_cancelled())

        return {
            "total_subscriptions": total,
            "active_subscriptions": active,
            "trial_subscriptions": trial,
            "cancelled_subscriptions": cancelled,
            "total_revenue": float(total_revenue),
            "monthly_recurring_revenue": float(mrr),
            "annual_recurring_revenue": float(arr),
            "by_plan": [{"name": k, "count": v["count"], "revenue": float(v["revenue"])} for k, v in by_plan.items()],
            "by_status": [{"status": k, "count": v} for k, v in by_status.items()],
        }
