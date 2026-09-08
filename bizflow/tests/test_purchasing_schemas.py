from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.purchasing.schemas import (
    GoodsReceiptCreateRequest,
    GoodsReceiptConfirmRequest,
    GoodsReceiptItemCreateRequest,
    PurchaseOrderApproveRequest,
    PurchaseOrderCreateRequest,
    PurchaseOrderItemCreateRequest,
    PurchaseRequisitionApproveRequest,
    PurchaseRequisitionCreateRequest,
    PurchaseRequisitionItemCreateRequest,
    PurchaseReturnApproveRequest,
)


def test_purchase_requisition_normalizes_priority_and_text() -> None:
    request = PurchaseRequisitionCreateRequest(
        title="  Buy packaging  ",
        priority=" HIGH ",
        department="  Operations  ",
        items=[
            PurchaseRequisitionItemCreateRequest(
                product_id=uuid4(),
                quantity=2,
                unit_price=Decimal("10.50"),
                notes="  needed soon  ",
            )
        ],
    )

    assert request.title == "Buy packaging"
    assert request.priority == "high"
    assert request.department == "Operations"
    assert request.items[0].notes == "needed soon"


def test_purchase_order_rejects_bad_currency_discount_and_naive_date() -> None:
    item = PurchaseOrderItemCreateRequest(
        product_id=uuid4(),
        quantity=1,
        unit_price=Decimal("100.00"),
        discount_type="fixed",
        discount_value=Decimal("10.00"),
    )

    with pytest.raises(PydanticValidationError):
        PurchaseOrderCreateRequest(
            supplier_id=uuid4(),
            currency="US1",
            items=[item],
        )

    with pytest.raises(PydanticValidationError):
        PurchaseOrderItemCreateRequest(
            product_id=uuid4(),
            quantity=1,
            unit_price=Decimal("100.00"),
            discount_type="percentage",
            discount_value=Decimal("101.00"),
        )

    with pytest.raises(PydanticValidationError):
        PurchaseOrderCreateRequest(
            supplier_id=uuid4(),
            expected_delivery_date=datetime.now().replace(microsecond=0),
            items=[item],
        )


def test_purchase_order_accepts_public_metadata_alias() -> None:
    request = PurchaseOrderCreateRequest(
        supplier_id=uuid4(),
        metadata={"source": "manual"},
        items=[
            PurchaseOrderItemCreateRequest(
                product_id=uuid4(),
                quantity=1,
                unit_price=Decimal("100.00"),
            )
        ],
    )

    assert request.metadata_ == {"source": "manual"}
    assert request.model_dump(by_alias=True)["metadata"] == {"source": "manual"}


def test_goods_receipt_rejects_naive_receipt_date() -> None:
    with pytest.raises(PydanticValidationError):
        GoodsReceiptCreateRequest(
            warehouse_id=uuid4(),
            receipt_date=datetime.now().replace(microsecond=0),
            items=[
                GoodsReceiptItemCreateRequest(
                    order_item_id=uuid4(),
                    product_id=uuid4(),
                    quantity=1,
                    unit_price=Decimal("5.00"),
                )
            ],
        )


def test_action_actor_fields_are_rejected_from_purchasing_bodies() -> None:
    with pytest.raises(PydanticValidationError):
        PurchaseRequisitionApproveRequest(approved_by=uuid4())

    with pytest.raises(PydanticValidationError):
        PurchaseOrderApproveRequest(approved_by=uuid4())

    with pytest.raises(PydanticValidationError):
        GoodsReceiptConfirmRequest(received_by=uuid4())

    with pytest.raises(PydanticValidationError):
        PurchaseReturnApproveRequest(approved_by=uuid4())
