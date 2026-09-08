"""Finance module Pydantic schemas for request/response validation."""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.common.enums import (
    AccountType,
    JournalEntryStatus,
    PaymentStatus,
    FinancialPeriodStatus,
    PaymentMethod,
)

# Shared constraints for monetary fields, matching the DB's Numeric(19, 4).
_MONEY_KWARGS = {"max_digits": 19, "decimal_places": 4}

# Shared identifier pattern: no dots (which would corrupt hierarchical
# account codes joined with "."), no whitespace.
_CODE_PATTERN = r"^[A-Za-z0-9_-]+$"
_REFERENCE_TYPE_PATTERN = r"^[a-z][a-z0-9_:-]{1,49}$"


def _require_tz_aware(value: datetime) -> datetime:
    """Reject naive datetimes — every timestamp column is timezone(True),
    and a naive input gets silently assigned a driver-dependent timezone
    at the DB boundary instead of failing loudly here."""
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value


def _resolve_callable(value: Any) -> Any:
    """Some ORM attributes (is_overdue, is_balanced) are methods, not
    properties — model_validate() does a plain getattr and hands us the
    bound method itself. Call it if so; pass through anything else
    (including values a caller supplies directly, e.g. in tests)."""
    return value() if callable(value) else value


def _strip_required(value: Any) -> Any:
    """Trim required text fields and reject whitespace-only input."""
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value cannot be blank")
    return cleaned


def _strip_optional(value: Any) -> Any:
    """Trim optional text fields and normalize blank strings to None."""
    if value is None:
        return None
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    return cleaned or None


def _normalize_code(value: Any) -> Any:
    """Normalize account codes before service uniqueness checks."""
    if not isinstance(value, str):
        return value
    cleaned = _strip_required(value).upper()
    if not re.match(_CODE_PATTERN, cleaned):
        raise ValueError("code may contain only letters, numbers, underscores, and hyphens")
    return cleaned


# ===== Account Schemas =====

class AccountCreateRequest(BaseModel):
    """Account creation request schema."""

    code: str = Field(..., min_length=1, max_length=20, pattern=_CODE_PATTERN, description="Account code")
    name: str = Field(..., min_length=1, max_length=255, description="Account name")
    description: Optional[str] = Field(None, max_length=500, description="Account description")
    account_type: AccountType = Field(..., description="Account type")
    parent_id: Optional[UUID] = Field(None, description="Parent account ID")
    is_active: bool = Field(True, description="Whether the account is active")
    is_system: bool = Field(False, description="Whether this is a system account")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_account_code = field_validator("code", mode="before")(_normalize_code)
    _normalize_name = field_validator("name", mode="before")(_strip_required)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)


class AccountUpdateRequest(BaseModel):
    """Account update request schema.

    parent_id is deliberately omitted: re-parenting affects the account
    hierarchy and full_code derivation and needs its own validated
    operation (cycle checks, etc.) rather than the generic update path —
    advertising it here would silently no-op against the repository.
    """

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Account name")
    description: Optional[str] = Field(None, max_length=500, description="Account description")
    is_active: Optional[bool] = Field(None, description="Whether the account is active")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_name = field_validator("name", mode="before")(_strip_optional)
    _normalize_description = field_validator("description", mode="before")(_strip_optional)


class AccountResponse(BaseModel):
    """Account response schema."""

    id: UUID
    organization_id: UUID
    parent_id: Optional[UUID]
    code: str
    name: str
    description: Optional[str]
    account_type: AccountType
    is_active: bool
    is_system: bool
    normal_balance: str
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AccountDetailResponse(AccountResponse):
    """Detailed account response with children."""

    children: list[AccountResponse] = Field(default_factory=list)


# ===== Financial Period Schemas =====

class FinancialPeriodCreateRequest(BaseModel):
    """Financial period creation request schema."""

    name: str = Field(..., min_length=1, max_length=100, description="Period name")
    start_date: datetime = Field(..., description="Period start date")
    end_date: datetime = Field(..., description="Period end date")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_name = field_validator("name", mode="before")(_strip_required)
    _validate_start_tz = field_validator("start_date")(_require_tz_aware)
    _validate_end_tz = field_validator("end_date")(_require_tz_aware)

    @model_validator(mode="after")
    def validate_dates(self) -> FinancialPeriodCreateRequest:
        """Validate that start_date is before end_date."""
        if self.start_date >= self.end_date:
            raise ValueError("start_date must be before end_date")
        return self


class FinancialPeriodResponse(BaseModel):
    """Financial period response schema."""

    id: UUID
    organization_id: UUID
    name: str
    start_date: datetime
    end_date: datetime
    status: FinancialPeriodStatus
    is_closed: bool
    closed_at: Optional[datetime]
    closed_by: Optional[UUID]
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FinancialPeriodCloseRequest(BaseModel):
    """Financial period close request.

    The authenticated actor is used as closed_by at the route/service boundary;
    clients must not be able to close a period on behalf of another user.
    """

    model_config = {"extra": "forbid"}


# ===== Journal Entry Schemas =====

class JournalEntryLineCreateRequest(BaseModel):
    """Journal entry line creation request."""

    account_id: UUID = Field(..., description="Account ID")
    description: Optional[str] = Field(None, max_length=500, description="Line description")
    debit: Decimal = Field(0, ge=0, **_MONEY_KWARGS, description="Debit amount")
    credit: Decimal = Field(0, ge=0, **_MONEY_KWARGS, description="Credit amount")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_description = field_validator("description", mode="before")(_strip_optional)

    @model_validator(mode="after")
    def validate_line(self) -> JournalEntryLineCreateRequest:
        """Validate that either debit or credit is non-zero."""
        if self.debit == 0 and self.credit == 0:
            raise ValueError("Either debit or credit must be non-zero")
        if self.debit > 0 and self.credit > 0:
            raise ValueError("Cannot have both debit and credit")
        return self


class JournalEntryCreateRequest(BaseModel):
    """Journal entry creation request schema."""

    period_id: UUID = Field(..., description="Financial period ID")
    entry_date: Optional[datetime] = Field(None, description="Entry date")
    description: str = Field(..., min_length=1, max_length=1000, description="Entry description")
    reference_type: Optional[str] = Field(None, max_length=50, pattern=_REFERENCE_TYPE_PATTERN, description="Reference type")
    reference_id: Optional[UUID] = Field(None, description="Reference document ID")
    lines: list[JournalEntryLineCreateRequest] = Field(
        ..., min_length=2, max_length=200, description="Entry lines"
    )
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_description = field_validator("description", mode="before")(_strip_required)
    _normalize_reference_type = field_validator("reference_type", mode="before")(_strip_optional)

    @field_validator("entry_date")
    @classmethod
    def _validate_entry_date_tz(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value) if value is not None else value

    @model_validator(mode="after")
    def validate_journal_entry(self) -> JournalEntryCreateRequest:
        """Validate that total debits equal total credits."""
        if (self.reference_type is None) != (self.reference_id is None):
            raise ValueError("reference_type and reference_id must be provided together")
        total_debits = sum((line.debit for line in self.lines), Decimal(0))
        total_credits = sum((line.credit for line in self.lines), Decimal(0))
        if total_debits != total_credits:
            raise ValueError(f"Total debits ({total_debits}) must equal total credits ({total_credits})")
        return self


class JournalEntryLineResponse(BaseModel):
    """Journal entry line response schema."""

    id: UUID
    entry_id: UUID
    account_id: UUID
    description: Optional[str]
    debit: Decimal
    credit: Decimal
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime

    # Nested fields
    account_code: Optional[str] = None
    account_name: Optional[str] = None

    model_config = {"from_attributes": True}


class JournalEntryResponse(BaseModel):
    """Journal entry response schema."""

    id: UUID
    organization_id: UUID
    period_id: UUID
    entry_number: str
    entry_date: datetime
    status: JournalEntryStatus
    description: str
    reference_type: Optional[str]
    reference_id: Optional[UUID]
    created_by: Optional[UUID]
    posted_by: Optional[UUID]
    posted_at: Optional[datetime]
    reversed_entry_id: Optional[UUID]
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    lines: list[JournalEntryLineResponse] = Field(default_factory=list)
    period_name: Optional[str] = None
    created_by_name: Optional[str] = None
    posted_by_name: Optional[str] = None
    total_debits: Optional[Decimal] = None
    total_credits: Optional[Decimal] = None
    is_balanced: Optional[bool] = None

    # is_balanced is a method on the model (JournalEntry.is_balanced()),
    # not a property — model_validate() hands us the bound method itself.
    _resolve_is_balanced = field_validator("is_balanced", mode="before")(_resolve_callable)

    model_config = {"from_attributes": True}


class JournalEntryDetailResponse(JournalEntryResponse):
    """Detailed journal entry response."""

    period: Optional[FinancialPeriodResponse] = None


class JournalEntryPostRequest(BaseModel):
    """Journal entry post request.

    The authenticated actor is used as posted_by at the route/service boundary;
    clients must not be able to post journals on behalf of another user.
    """

    model_config = {"extra": "forbid"}


# ===== Receivable Schemas =====

class ReceivableCreateRequest(BaseModel):
    """Receivable creation request schema."""

    customer_id: UUID = Field(..., description="Customer ID")
    invoice_id: Optional[UUID] = Field(None, description="Invoice ID")
    reference_number: str = Field(..., min_length=1, max_length=50, description="Reference number")
    amount: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Total amount")
    due_date: Optional[datetime] = Field(None, description="Due date")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_reference_number = field_validator("reference_number", mode="before")(_strip_required)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)

    @field_validator("due_date")
    @classmethod
    def _validate_due_date_tz(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value) if value is not None else value


class ReceivableResponse(BaseModel):
    """Receivable response schema."""

    id: UUID
    organization_id: UUID
    customer_id: UUID
    invoice_id: Optional[UUID]
    reference_number: str
    amount: Decimal
    amount_paid: Decimal
    balance: Decimal
    due_date: Optional[datetime]
    status: PaymentStatus
    notes: Optional[str]
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    customer_name: Optional[str] = None
    is_overdue: Optional[bool] = None

    # is_overdue is a method on the model (Receivable.is_overdue()), not a
    # property — same reasoning as JournalEntryResponse.is_balanced above.
    _resolve_is_overdue = field_validator("is_overdue", mode="before")(_resolve_callable)

    model_config = {"from_attributes": True}


class ReceivablePaymentRequest(BaseModel):
    """Receivable payment request schema."""

    amount: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Payment amount")
    payment_date: Optional[datetime] = Field(None, description="Payment date")
    payment_method: PaymentMethod = Field(PaymentMethod.BANK_TRANSFER, description="Payment method")
    reference_number: Optional[str] = Field(None, max_length=100, description="Reference number")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Provider-neutral payment metadata")

    _normalize_reference_number = field_validator("reference_number", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)

    @field_validator("payment_date")
    @classmethod
    def _validate_payment_date_tz(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value) if value is not None else value


# ===== Payable Schemas =====

class PayableCreateRequest(BaseModel):
    """Payable creation request schema."""

    supplier_id: UUID = Field(..., description="Supplier ID")
    purchase_order_id: Optional[UUID] = Field(None, description="Purchase order ID")
    reference_number: str = Field(..., min_length=1, max_length=50, description="Reference number")
    amount: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Total amount")
    due_date: Optional[datetime] = Field(None, description="Due date")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    _normalize_reference_number = field_validator("reference_number", mode="before")(_strip_required)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)

    @field_validator("due_date")
    @classmethod
    def _validate_due_date_tz(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value) if value is not None else value


class PayableResponse(BaseModel):
    """Payable response schema."""

    id: UUID
    organization_id: UUID
    supplier_id: UUID
    purchase_order_id: Optional[UUID]
    reference_number: str
    amount: Decimal
    amount_paid: Decimal
    balance: Decimal
    due_date: Optional[datetime]
    status: PaymentStatus
    notes: Optional[str]
    extra_metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    # Nested fields
    supplier_name: Optional[str] = None
    is_overdue: Optional[bool] = None

    # is_overdue is a method on the model (Payable.is_overdue()), not a
    # property — same reasoning as ReceivableResponse.is_overdue above.
    _resolve_is_overdue = field_validator("is_overdue", mode="before")(_resolve_callable)

    model_config = {"from_attributes": True}


class PayablePaymentRequest(BaseModel):
    """Payable payment request schema."""

    amount: Decimal = Field(..., gt=0, **_MONEY_KWARGS, description="Payment amount")
    payment_date: Optional[datetime] = Field(None, description="Payment date")
    payment_method: PaymentMethod = Field(PaymentMethod.BANK_TRANSFER, description="Payment method")
    reference_number: Optional[str] = Field(None, max_length=100, description="Reference number")
    notes: Optional[str] = Field(None, max_length=500, description="Additional notes")
    extra_metadata: Optional[dict[str, Any]] = Field(None, description="Provider-neutral payment metadata")

    _normalize_reference_number = field_validator("reference_number", mode="before")(_strip_optional)
    _normalize_notes = field_validator("notes", mode="before")(_strip_optional)

    @field_validator("payment_date")
    @classmethod
    def _validate_payment_date_tz(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _require_tz_aware(value) if value is not None else value


# ===== Trial Balance Schemas =====

class TrialBalanceItem(BaseModel):
    """Trial balance item."""

    account_id: UUID
    account_code: str
    account_name: str
    account_type: AccountType
    debit_balance: Decimal
    credit_balance: Decimal
    net_balance: Decimal


class TrialBalanceResponse(BaseModel):
    """Trial balance response."""

    period_id: UUID
    period_name: str
    total_debits: Decimal
    total_credits: Decimal
    items: list[TrialBalanceItem]


class AccountBalanceResponse(BaseModel):
    """Account balance response."""

    account_id: UUID
    account_code: str
    account_name: str
    period_id: UUID
    period_name: str
    opening_balance: Decimal
    closing_balance: Decimal
    total_debits: Decimal
    total_credits: Decimal
