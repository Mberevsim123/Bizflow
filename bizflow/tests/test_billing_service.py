from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.modules.billing.enums import BillingPeriod, InvoiceStatus, PaymentMethod, SubscriptionStatus
from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.modules.billing.service import BillingService


class FakeSession:
    def __init__(self) -> None:
        self.added = []

    def add(self, obj) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class FakePlanRepository:
    def __init__(self, plans: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.plans = plans or {}

    async def get_by_id_or_raise(self, plan_id: UUID, organization_id: UUID | None = None):
        plan = self.plans.get(plan_id)
        if plan is None or (organization_id is not None and plan.organization_id != organization_id):
            raise ResourceNotFoundError("SubscriptionPlan", str(plan_id))
        return plan


class FakeCustomerRepository:
    def __init__(self, customers: dict[UUID, SimpleNamespace]) -> None:
        self.customers = customers

    async def get_by_id_or_raise(self, customer_id: UUID, organization_id: UUID):
        customer = self.customers.get(customer_id)
        if customer is None or customer.organization_id != organization_id:
            raise ResourceNotFoundError("Customer", str(customer_id))
        return customer


class FakeSubscriptionRepository:
    def __init__(self) -> None:
        self.created = False

    async def get_active_by_customer(self, customer_id: UUID, organization_id: UUID | None = None):
        return None

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), **kwargs)


class FakeInvoiceRepository:
    def __init__(self, invoices: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.invoices = invoices or {}

    async def get_by_id(self, invoice_id: UUID, organization_id: UUID | None = None):
        invoice = self.invoices.get(invoice_id)
        if invoice is None or (organization_id is not None and invoice.organization_id != organization_id):
            return None
        return invoice

    async def get_by_id_or_raise(self, invoice_id: UUID, organization_id: UUID | None = None):
        invoice = self.invoices.get(invoice_id)
        if invoice is None or (organization_id is not None and invoice.organization_id != organization_id):
            raise ResourceNotFoundError("BillingInvoice", str(invoice_id))
        return invoice


class FakePaymentRepository:
    def __init__(self) -> None:
        self.created = False
        self.created_kwargs = None

    async def create(self, **kwargs):
        self.created = True
        self.created_kwargs = kwargs
        return SimpleNamespace(id=uuid4(), **kwargs)

    async def get_by_transaction_id(self, transaction_id: str, organization_id: UUID | None = None):
        return None


def build_service() -> BillingService:
    return BillingService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_subscription_requires_plan_in_current_organization() -> None:
    organization_id = uuid4()
    plan_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    subscription_repo = FakeSubscriptionRepository()
    service._plan_repo = FakePlanRepository(
        {
            plan_id: SimpleNamespace(
                id=plan_id,
                organization_id=uuid4(),
                is_active=True,
                trial_days=0,
                billing_period=BillingPeriod.MONTHLY,
                get_period_days=lambda: 30,
            )
        }
    )
    service._subscription_repo = subscription_repo

    with pytest.raises(ResourceNotFoundError):
        await service.create_subscription(
            organization_id=organization_id,
            plan_id=plan_id,
            customer_id=customer_id,
        )

    assert subscription_repo.created is False


@pytest.mark.asyncio
async def test_apply_external_payment_transaction_records_billing_payment_once() -> None:
    organization_id = uuid4()
    invoice_id = uuid4()
    subscription_id = uuid4()
    transaction_id = uuid4()
    service = build_service()
    payment_repo = FakePaymentRepository()

    class Invoice(SimpleNamespace):
        def record_payment(self, amount: Decimal) -> None:
            self.paid_amount += amount
            self.balance_due -= amount
            self.status = InvoiceStatus.PAID if self.balance_due <= 0 else InvoiceStatus.PARTIALLY_PAID

    invoice = Invoice(
        id=invoice_id,
        organization_id=organization_id,
        customer_id=uuid4(),
        subscription_id=subscription_id,
        status=InvoiceStatus.SENT,
        total=Decimal("25.00"),
        paid_amount=Decimal("0"),
        balance_due=Decimal("25.00"),
    )
    service._invoice_repo = FakeInvoiceRepository({invoice_id: invoice})
    service._payment_repo = payment_repo
    class EmptySubscriptionRepository:
        async def get_by_id(self, *args, **kwargs):
            return None

    service._subscription_repo = EmptySubscriptionRepository()
    transaction = SimpleNamespace(
        id=transaction_id,
        organization_id=organization_id,
        billing_invoice_id=invoice_id,
        payment_purpose="bizflow_subscription",
        payment_method="card",
        amount=Decimal("25.00"),
        provider="paystack",
        provider_reference="provider-ref",
        internal_reference="BFSUB-123",
    )

    await service.apply_external_payment_transaction(transaction)

    assert payment_repo.created is True
    assert payment_repo.created_kwargs["transaction_id"] == str(transaction_id)
    assert payment_repo.created_kwargs["amount"] == Decimal("25.00")
    assert invoice.balance_due == Decimal("0.00")
    assert invoice.status == InvoiceStatus.PAID


@pytest.mark.asyncio
async def test_create_subscription_requires_customer_in_current_organization() -> None:
    organization_id = uuid4()
    plan_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    subscription_repo = FakeSubscriptionRepository()
    service._plan_repo = FakePlanRepository(
        {
            plan_id: SimpleNamespace(
                id=plan_id,
                organization_id=organization_id,
                is_active=True,
                trial_days=0,
                get_period_days=lambda: 30,
            )
        }
    )
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=uuid4())}
    )
    service._subscription_repo = subscription_repo

    with pytest.raises(ResourceNotFoundError):
        await service.create_subscription(
            organization_id=organization_id,
            plan_id=plan_id,
            customer_id=customer_id,
        )

    assert subscription_repo.created is False


@pytest.mark.asyncio
async def test_record_payment_requires_invoice_in_current_organization() -> None:
    organization_id = uuid4()
    invoice_id = uuid4()
    service = build_service()
    payment_repo = FakePaymentRepository()
    service._invoice_repo = FakeInvoiceRepository(
        {
            invoice_id: SimpleNamespace(
                id=invoice_id,
                organization_id=uuid4(),
                customer_id=uuid4(),
                subscription_id=None,
                status=InvoiceStatus.SENT,
                balance_due=Decimal("25.00"),
            )
        }
    )
    service._payment_repo = payment_repo

    with pytest.raises(ResourceNotFoundError):
        await service.record_payment(
            invoice_id=invoice_id,
            organization_id=organization_id,
            amount=Decimal("10.00"),
            method=PaymentMethod.BANK_TRANSFER,
        )

    assert payment_repo.created is False


@pytest.mark.asyncio
async def test_create_subscription_rejects_existing_active_subscription() -> None:
    class ExistingSubscriptionRepository(FakeSubscriptionRepository):
        async def get_active_by_customer(self, customer_id: UUID, organization_id: UUID | None = None):
            return SimpleNamespace(id=uuid4(), status=SubscriptionStatus.ACTIVE)

    organization_id = uuid4()
    plan_id = uuid4()
    customer_id = uuid4()
    service = build_service()
    subscription_repo = ExistingSubscriptionRepository()
    service._plan_repo = FakePlanRepository(
        {
            plan_id: SimpleNamespace(
                id=plan_id,
                organization_id=organization_id,
                is_active=True,
                trial_days=0,
                get_period_days=lambda: 30,
            )
        }
    )
    service._customer_repo = FakeCustomerRepository(
        {customer_id: SimpleNamespace(id=customer_id, organization_id=organization_id)}
    )
    service._subscription_repo = subscription_repo

    with pytest.raises(ConflictError):
        await service.create_subscription(
            organization_id=organization_id,
            plan_id=plan_id,
            customer_id=customer_id,
        )

    assert subscription_repo.created is False
