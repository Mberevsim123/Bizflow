from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.billing.schemas import (
    BillingInvoiceCreateRequest,
    BillingInvoiceItemCreateRequest,
    PaymentRequest,
    SubscriptionCreateRequest,
    SubscriptionPlanCreateRequest,
    SubscriptionUsageReportRequest,
)


def test_billing_plan_normalizes_slug_text_and_metadata_alias() -> None:
    request = SubscriptionPlanCreateRequest(
        name="  Pro Plan  ",
        slug=" Pro Plan! ",
        description="  Monthly tier  ",
        metadata={"tier": "pro"},
    )

    assert request.name == "Pro Plan"
    assert request.slug == "pro-plan"
    assert request.description == "Monthly tier"
    assert request.metadata_ == {"tier": "pro"}
    assert request.model_dump(by_alias=True)["metadata"] == {"tier": "pro"}


def test_subscription_and_invoice_reject_bad_currency_and_naive_dates() -> None:
    with pytest.raises(PydanticValidationError):
        SubscriptionCreateRequest(
            plan_id=uuid4(),
            customer_id=uuid4(),
            currency="US1",
        )

    with pytest.raises(PydanticValidationError):
        SubscriptionCreateRequest(
            plan_id=uuid4(),
            customer_id=uuid4(),
            start_date=datetime.now().replace(microsecond=0),
        )

    with pytest.raises(PydanticValidationError):
        BillingInvoiceCreateRequest(
            customer_id=uuid4(),
            due_date=datetime.now().replace(microsecond=0),
            items=[
                BillingInvoiceItemCreateRequest(
                    description="Hosting",
                    quantity=1,
                    unit_price=Decimal("25.00"),
                )
            ],
        )


def test_usage_report_requires_forward_time_window() -> None:
    now = datetime.now().astimezone().replace(microsecond=0)

    with pytest.raises(PydanticValidationError):
        SubscriptionUsageReportRequest(
            subscription_id=uuid4(),
            start_date=now,
            end_date=now,
        )


def test_payment_request_normalizes_text_and_metadata_alias() -> None:
    request = PaymentRequest(
        invoice_id=uuid4(),
        amount=Decimal("10.00"),
        transaction_id="  trx-123  ",
        notes="  paid by transfer  ",
        metadata={"provider": "manual"},
    )

    assert request.transaction_id == "trx-123"
    assert request.notes == "paid by transfer"
    assert request.metadata_ == {"provider": "manual"}
