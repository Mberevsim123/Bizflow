from __future__ import annotations

from decimal import Decimal
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.payments.enums import PaymentMethod, PaymentProviderCode, PaymentPurpose, PaymentRefundStatus, PaymentStatus
from app.modules.payments.provider import NormalizedWebhookEvent, PaymentRefundResult
from app.modules.payments.service import PaymentService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeRegistry:
    def __init__(self, provider: object) -> None:
        self.provider = provider

    def get(self, provider_code: PaymentProviderCode) -> object:
        return self.provider


def test_generate_internal_reference_uses_purpose_prefixes() -> None:
    service = PaymentService(FakeSession())  # type: ignore[arg-type]

    assert service.generate_internal_reference(PaymentPurpose.COMMERCE_ORDER).startswith("BFCOM-")
    assert service.generate_internal_reference(PaymentPurpose.BIZFLOW_SUBSCRIPTION).startswith("BFSUB-")


def test_validate_transaction_scope_requires_tenant_and_matching_reference() -> None:
    service = PaymentService(FakeSession())  # type: ignore[arg-type]
    organization_id = uuid4()

    with pytest.raises(ValidationError):
        service._validate_transaction_scope(
            payment_purpose=PaymentPurpose.COMMERCE_ORDER,
            organization_id=None,
            order_id=uuid4(),
            subscription_id=None,
            billing_invoice_id=None,
        )

    with pytest.raises(ValidationError):
        service._validate_transaction_scope(
            payment_purpose=PaymentPurpose.COMMERCE_ORDER,
            organization_id=organization_id,
            order_id=None,
            subscription_id=None,
            billing_invoice_id=None,
        )

    with pytest.raises(ValidationError):
        service._validate_transaction_scope(
            payment_purpose=PaymentPurpose.BIZFLOW_SUBSCRIPTION,
            organization_id=organization_id,
            order_id=None,
            subscription_id=None,
            billing_invoice_id=None,
        )


@pytest.mark.asyncio
async def test_create_transaction_creates_pending_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    service = PaymentService(FakeSession())  # type: ignore[arg-type]
    organization_id = uuid4()
    order_id = uuid4()
    transaction_id = uuid4()
    created_attempts: list[dict[str, object]] = []

    async def fake_create(**kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(id=transaction_id, organization_id=kwargs["organization_id"])

    async def fake_attempt_create(**kwargs: object) -> SimpleNamespace:
        created_attempts.append(kwargs)
        return SimpleNamespace(**kwargs)

    async def fake_get_by_id_or_raise(id_: object, organization: object) -> SimpleNamespace:
        return SimpleNamespace(id=id_, organization_id=organization, attempts=created_attempts)

    monkeypatch.setattr(service._transaction_repo, "create", fake_create)
    monkeypatch.setattr(service._attempt_repo, "create", fake_attempt_create)
    monkeypatch.setattr(service._transaction_repo, "get_by_id_or_raise", fake_get_by_id_or_raise)

    transaction = await service.create_transaction(
        organization_id=organization_id,
        order_id=order_id,
        provider=PaymentProviderCode.PAYSTACK,
        payment_method=PaymentMethod.CARD,
        payment_purpose=PaymentPurpose.COMMERCE_ORDER,
        amount=Decimal("5000.00"),
        currency="ngn",
    )

    assert transaction.id == transaction_id
    assert created_attempts == [
        {
            "transaction_id": transaction_id,
            "provider": "paystack",
            "status": "pending",
            "attempt_number": 1,
        }
    ]


@pytest.mark.asyncio
async def test_process_provider_webhook_ignores_duplicate_event() -> None:
    class Provider:
        async def verify_webhook(self, headers: object, body: bytes) -> NormalizedWebhookEvent:
            return NormalizedWebhookEvent(
                provider=PaymentProviderCode.PAYSTACK,
                event_id="evt_1",
                event_type="charge.success",
                internal_reference="BFCOM-1",
                provider_reference="123",
                status=PaymentStatus.SUCCESS,
                amount=Decimal("10.00"),
                currency="NGN",
                raw={"event": "charge.success"},
            )

    service = PaymentService(FakeSession(), FakeRegistry(Provider()))  # type: ignore[arg-type]
    existing_event = SimpleNamespace(
        event_type="charge.success",
        processed_at=datetime.now(timezone.utc),
        transaction_id=uuid4(),
        internal_reference="BFCOM-1",
    )

    async def fake_existing(provider: PaymentProviderCode, event_id: str) -> SimpleNamespace:
        return existing_event

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(service._event_repo, "get_by_provider_event_id", fake_existing)
    try:
        result = await service.process_provider_webhook(
            provider_code=PaymentProviderCode.PAYSTACK,
            headers={},
            body=b"{}",
        )
    finally:
        monkeypatch.undo()

    assert result["duplicate"] is True
    assert result["processed"] is True
    assert result["event_id"] == "evt_1"


@pytest.mark.asyncio
async def test_process_provider_webhook_marks_transaction_success_and_records_order_payment(monkeypatch: pytest.MonkeyPatch) -> None:
    organization_id = uuid4()
    order_id = uuid4()
    transaction_id = uuid4()
    recorded: list[Decimal] = []

    class Provider:
        async def verify_webhook(self, headers: object, body: bytes) -> NormalizedWebhookEvent:
            return NormalizedWebhookEvent(
                provider=PaymentProviderCode.PAYSTACK,
                event_id="evt_2",
                event_type="charge.success",
                internal_reference="BFCOM-2",
                provider_reference="456",
                status=PaymentStatus.SUCCESS,
                amount=Decimal("10.00"),
                currency="NGN",
                raw={"event": "charge.success"},
            )

    class Transaction(SimpleNamespace):
        def mark_success(self, provider_reference: str | None = None) -> None:
            self.status = PaymentStatus.SUCCESS.value
            self.provider_reference = provider_reference

        def mark_failed(self) -> None:
            self.status = PaymentStatus.FAILED.value

        def mark_processing(self, provider_reference: str | None = None) -> None:
            self.status = PaymentStatus.PROCESSING.value
            self.provider_reference = provider_reference

    class Order(SimpleNamespace):
        def record_payment(self, amount: Decimal) -> None:
            recorded.append(amount)
            self.paid_amount += amount
            self.balance_due -= amount

    class FakeSalesOrderRepository:
        def __init__(self, session: object) -> None:
            self.session = session

        async def get_by_id(self, lookup_order_id: object, lookup_org_id: object) -> Order:
            assert lookup_order_id == order_id
            assert lookup_org_id == organization_id
            return Order(paid_amount=Decimal("0"), balance_due=Decimal("10.00"))

    service = PaymentService(FakeSession(), FakeRegistry(Provider()))  # type: ignore[arg-type]
    transaction = Transaction(
        id=transaction_id,
        organization_id=organization_id,
        order_id=order_id,
        status=PaymentStatus.PROCESSING.value,
        amount=Decimal("10.00"),
        currency="NGN",
        payment_purpose=PaymentPurpose.COMMERCE_ORDER.value,
    )
    event = SimpleNamespace(processed_at=None)

    async def fake_missing(provider: PaymentProviderCode, event_id: str) -> None:
        return None

    async def fake_get_by_reference(reference: str) -> Transaction:
        return transaction

    async def fake_create_event(**kwargs: object) -> SimpleNamespace:
        event.__dict__.update(kwargs)
        return event

    async def fake_mark_processed(event_obj: object, processed_at: object) -> object:
        event.processed_at = processed_at
        return event

    monkeypatch.setattr(service._event_repo, "get_by_provider_event_id", fake_missing)
    monkeypatch.setattr(service._transaction_repo, "get_by_internal_reference", fake_get_by_reference)
    monkeypatch.setattr(service._event_repo, "create", fake_create_event)
    monkeypatch.setattr(service._event_repo, "mark_processed", fake_mark_processed)
    monkeypatch.setattr("app.modules.sales.repository.SalesOrderRepository", FakeSalesOrderRepository)

    result = await service.process_provider_webhook(
        provider_code=PaymentProviderCode.PAYSTACK,
        headers={},
        body=b"{}",
    )

    assert result["processed"] is True
    assert result["duplicate"] is False
    assert transaction.status == PaymentStatus.SUCCESS.value
    assert transaction.provider_reference == "456"
    assert recorded == [Decimal("10.00")]
    assert event.processed_at is not None


@pytest.mark.asyncio
async def test_refund_transaction_creates_refund_and_marks_transaction_refunded(monkeypatch: pytest.MonkeyPatch) -> None:
    organization_id = uuid4()
    transaction_id = uuid4()
    created_refunds: list[dict[str, object]] = []

    class Provider:
        async def refund_payment(self, reference: str, amount: Decimal | None = None) -> PaymentRefundResult:
            assert reference == "PS-1"
            assert amount == Decimal("10.00")
            return PaymentRefundResult(
                provider=PaymentProviderCode.PAYSTACK,
                refund_reference="RF-1",
                provider_reference="PS-1",
                internal_reference="BFCOM-REFUND",
                status=PaymentRefundStatus.SUCCESS,
                amount=amount or Decimal("0"),
                currency="NGN",
                raw={"status": True},
            )

    class Transaction(SimpleNamespace):
        def mark_refunded(self, partial: bool = False) -> None:
            self.status = PaymentStatus.PARTIALLY_REFUNDED.value if partial else PaymentStatus.REFUNDED.value

    service = PaymentService(FakeSession(), FakeRegistry(Provider()))  # type: ignore[arg-type]
    transaction = Transaction(
        id=transaction_id,
        organization_id=organization_id,
        provider=PaymentProviderCode.PAYSTACK.value,
        provider_reference="PS-1",
        internal_reference="BFCOM-REFUND",
        status=PaymentStatus.SUCCESS.value,
        amount=Decimal("10.00"),
        currency="NGN",
    )

    async def fake_get_by_id_or_raise(lookup_id: object, lookup_org_id: object) -> Transaction:
        assert lookup_id == transaction_id
        assert lookup_org_id == organization_id
        return transaction

    async def fake_sum_successful_by_transaction(lookup_id: object) -> Decimal:
        assert lookup_id == transaction_id
        return Decimal("0")

    async def fake_create_refund(**kwargs: object) -> SimpleNamespace:
        created_refunds.append(kwargs)
        return SimpleNamespace(id=uuid4(), **kwargs)

    monkeypatch.setattr(service._transaction_repo, "get_by_id_or_raise", fake_get_by_id_or_raise)
    monkeypatch.setattr(service._refund_repo, "sum_successful_by_transaction", fake_sum_successful_by_transaction)
    monkeypatch.setattr(service._refund_repo, "create", fake_create_refund)

    refund = await service.refund_transaction(
        transaction_id=transaction_id,
        organization_id=organization_id,
        amount=Decimal("10.00"),
        reason="customer request",
    )

    assert refund.refund_reference == "RF-1"
    assert transaction.status == PaymentStatus.REFUNDED.value
    assert created_refunds[0]["amount"] == Decimal("10.00")
    assert created_refunds[0]["status"] == PaymentRefundStatus.SUCCESS.value
