from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import AccountType
from app.modules.finance.schemas import (
    AccountCreateRequest,
    FinancialPeriodCloseRequest,
    JournalEntryCreateRequest,
    JournalEntryLineCreateRequest,
    JournalEntryPostRequest,
    ReceivablePaymentRequest,
)


def test_account_create_request_normalizes_code_and_text() -> None:
    request = AccountCreateRequest(
        code=" cash-100 ",
        name="  Cash account  ",
        description="   Operating cash account   ",
        account_type=AccountType.ASSET,
    )

    assert request.code == "CASH-100"
    assert request.name == "Cash account"
    assert request.description == "Operating cash account"


def test_journal_entry_requires_reference_type_and_id_together() -> None:
    with pytest.raises(PydanticValidationError):
        JournalEntryCreateRequest(
            period_id=uuid4(),
            entry_date=datetime.now(timezone.utc),
            description="Invoice accrual",
            reference_id=uuid4(),
            lines=[
                JournalEntryLineCreateRequest(
                    account_id=uuid4(),
                    debit=Decimal("100.00"),
                    credit=Decimal("0.00"),
                ),
                JournalEntryLineCreateRequest(
                    account_id=uuid4(),
                    debit=Decimal("0.00"),
                    credit=Decimal("100.00"),
                ),
            ],
        )


def test_actor_fields_are_rejected_from_finance_action_bodies() -> None:
    with pytest.raises(PydanticValidationError):
        FinancialPeriodCloseRequest(closed_by=uuid4())

    with pytest.raises(PydanticValidationError):
        JournalEntryPostRequest(posted_by=uuid4())


def test_receivable_payment_request_keeps_provider_metadata_and_strips_text() -> None:
    request = ReceivablePaymentRequest(
        amount=Decimal("55.25"),
        reference_number="  provider-ref-1  ",
        notes="   settled via integration callback   ",
        extra_metadata={"provider": "bank_gateway", "provider_reference": "txn_123"},
    )

    assert request.reference_number == "provider-ref-1"
    assert request.notes == "settled via integration callback"
    assert request.extra_metadata == {
        "provider": "bank_gateway",
        "provider_reference": "txn_123",
    }
