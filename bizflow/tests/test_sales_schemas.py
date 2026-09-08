from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.sales.schemas import (
    InvoiceCreateRequest,
    SalesOrderCreateRequest,
    SalesOrderItemCreateRequest,
    SalesQuotationCreateRequest,
    SalesQuotationItemCreateRequest,
)


def test_sales_order_normalizes_currency_text_and_metadata_alias() -> None:
    request = SalesOrderCreateRequest(
        customer_id=uuid4(),
        currency=" ngn ",
        shipping_method="  pickup  ",
        notes="  urgent  ",
        metadata={"channel": "counter"},
        items=[
            SalesOrderItemCreateRequest(
                product_id=uuid4(),
                quantity=1,
                unit_price=Decimal("100.00"),
            )
        ],
    )

    assert request.currency == "NGN"
    assert request.shipping_method == "pickup"
    assert request.notes == "urgent"
    assert request.metadata_ == {"channel": "counter"}
    assert request.model_dump(by_alias=True)["metadata"] == {"channel": "counter"}


def test_sales_schemas_reject_bad_currency_discount_and_naive_dates() -> None:
    with pytest.raises(PydanticValidationError):
        SalesQuotationCreateRequest(
            customer_id=uuid4(),
            currency="US1",
            items=[
                SalesQuotationItemCreateRequest(
                    product_id=uuid4(),
                    quantity=1,
                    unit_price=Decimal("100.00"),
                )
            ],
        )

    with pytest.raises(PydanticValidationError):
        SalesOrderItemCreateRequest(
            product_id=uuid4(),
            quantity=1,
            unit_price=Decimal("100.00"),
            discount_type="percentage",
            discount_value=Decimal("101.00"),
        )

    with pytest.raises(PydanticValidationError):
        SalesOrderCreateRequest(
            customer_id=uuid4(),
            order_date=datetime.now().replace(microsecond=0),
            items=[
                SalesOrderItemCreateRequest(
                    product_id=uuid4(),
                    quantity=1,
                    unit_price=Decimal("100.00"),
                )
            ],
        )

    with pytest.raises(PydanticValidationError):
        InvoiceCreateRequest(due_date=datetime.now().replace(microsecond=0))


def test_invoice_create_body_rejects_contradictory_order_id() -> None:
    with pytest.raises(PydanticValidationError):
        InvoiceCreateRequest(order_id=uuid4())
