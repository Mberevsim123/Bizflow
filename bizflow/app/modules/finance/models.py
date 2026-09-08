"""Finance module SQLAlchemy ORM models.

Defines the database schema for financial management.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey, Money
from app.common.utils import utc_now
from app.core.database import Base
from app.common.enums import (
    AccountType,
    JournalEntryStatus,
    PaymentStatus,
    FinancialPeriodStatus,
    PaymentMethod,
)

if TYPE_CHECKING:
    from app.modules.organization.models import Organization
    from app.modules.crm.models import Customer, Supplier
    from app.modules.sales.models import Invoice
    from app.modules.purchasing.models import PurchaseOrder
    from app.modules.identity.models import User


class FinancialPeriod(Base):

    __tablename__ = "financial_periods"

    id: Mapped[PrimaryKey] = mapped_column(primary_key=True, default=uuid4, doc="Unique period identifier",)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, doc="Associated organization ID",)
    name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Period name",)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, doc="Period start date",)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, doc="Period end date",)
    status: Mapped[FinancialPeriodStatus] = mapped_column(SQLEnum(FinancialPeriodStatus), default=FinancialPeriodStatus.OPEN, nullable=False, doc="Period status",)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Closure timestamp",
    )
    closed_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who closed the period",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    closed_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[closed_by],
        lazy="selectin",
        viewonly=True,
    )
    journal_entries: Mapped[list["JournalEntry"]] = relationship(
        back_populates="period",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_financial_periods_organization_id", "organization_id"),
        Index("ix_financial_periods_status", "status"),
        Index("ix_financial_periods_start_date", "start_date"),
        Index("ix_financial_periods_end_date", "end_date"),
        Index("ix_financial_periods_closed_by", "closed_by"),
        UniqueConstraint(
            "organization_id",
            "name",
            name="uq_financial_periods_org_name",
        ),
        CheckConstraint(
            "start_date < end_date",
            name="ck_financial_periods_date_order",
        ),
    )

    @property
    def is_closed(self) -> bool:
        """Whether the period is closed. Derived from status to avoid a
        second, independently-mutable source of truth."""
        return self.status == FinancialPeriodStatus.CLOSED

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        start_date: datetime,
        end_date: datetime,
        **kwargs: Any,
    ) -> FinancialPeriod:
        """Create a new financial period instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            start_date=start_date,
            end_date=end_date,
            **kwargs,
        )

    def close(self, closed_by: UUID) -> None:
        """Close the financial period."""
        self.status = FinancialPeriodStatus.CLOSED
        self.closed_at = utc_now()
        self.closed_by = closed_by

    def lock(self) -> None:
        """Lock the financial period."""
        self.status = FinancialPeriodStatus.LOCKED

    def unlock(self) -> None:
        """Unlock the financial period."""
        self.status = FinancialPeriodStatus.OPEN

    def __repr__(self) -> str:
        return f"<FinancialPeriod(id={self.id}, name={self.name})>"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique account identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    parent_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"),
        nullable=True,
        doc="Parent account ID",
    )
    code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        doc="Account code",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Account name",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Account description",
    )
    account_type: Mapped[AccountType] = mapped_column(
        SQLEnum(AccountType),
        nullable=False,
        doc="Account type",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the account is active",
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether this is a system account",
    )
    normal_balance: Mapped[str] = mapped_column(
        String(6),
        default="debit",
        nullable=False,
        doc="Normal balance side (debit/credit)",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    parent: Mapped[Optional["Account"]] = relationship(
        remote_side=[id],
        lazy="selectin",
    )
    # NOTE: no delete-orphan cascade here — the FK is ondelete="SET NULL", so
    # deleting a parent account should orphan (not cascade-delete) its
    # children regardless of whether the delete happens through the ORM or
    # raw SQL. If cascading deletes of sub-accounts is actually desired,
    # change parent_id's ondelete to "CASCADE" to match and keep both
    # consistent.
    children: Mapped[list["Account"]] = relationship(
        back_populates="parent",
        lazy="selectin",
    )
    balances: Mapped[list["AccountBalance"]] = relationship(
        back_populates="account",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    journal_lines: Mapped[list["JournalEntryLine"]] = relationship(
        back_populates="account",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_accounts_organization_id", "organization_id"),
        Index("ix_accounts_parent_id", "parent_id"),
        Index("ix_accounts_code", "code"),
        Index("ix_accounts_account_type", "account_type"),
        Index("ix_accounts_is_active", "is_active"),
        UniqueConstraint(
            "organization_id",
            "code",
            name="uq_accounts_org_code",
        ),
        CheckConstraint(
            "normal_balance IN ('debit', 'credit')",
            name="ck_accounts_normal_balance_valid",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        code: str,
        name: str,
        account_type: AccountType,
        **kwargs: Any,
    ) -> Account:
        """Create a new account instance."""
        normal_balance = "debit" if account_type in [
            AccountType.ASSET,
            AccountType.EXPENSE,
            AccountType.COST_OF_GOODS_SOLD,
        ] else "credit"

        return cls(
            organization_id=organization_id,
            code=code.strip(),
            name=name.strip(),
            account_type=account_type,
            normal_balance=normal_balance,
            **kwargs,
        )

    def get_full_code(self) -> str:
        """Get the full account code including parent prefixes."""
        if self.parent:
            return f"{self.parent.get_full_code()}.{self.code}"
        return self.code

    def get_full_name(self) -> str:
        """Get the full account name including parent names."""
        if self.parent:
            return f"{self.parent.get_full_name()} > {self.name}"
        return self.name

    def is_debit_account(self) -> bool:
        """Check if this is a debit-normal account."""
        return self.normal_balance == "debit"

    def is_credit_account(self) -> bool:
        """Check if this is a credit-normal account."""
        return self.normal_balance == "credit"

    def __repr__(self) -> str:
        return f"<Account(id={self.id}, code={self.code}, name={self.name})>"


class AccountBalance(Base):
    __tablename__ = "account_balances"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique balance identifier",
    )
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        doc="Account ID",
    )
    period_id: Mapped[UUID] = mapped_column(
        ForeignKey("financial_periods.id", ondelete="CASCADE"),
        nullable=False,
        doc="Financial period ID",
    )
    opening_balance: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Opening balance",
    )
    closing_balance: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Closing balance",
    )
    total_debits: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total debits for the period",
    )
    total_credits: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Total credits for the period",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    account: Mapped["Account"] = relationship(back_populates="balances", lazy="selectin")
    period: Mapped["FinancialPeriod"] = relationship(lazy="selectin", viewonly=True)

    __table_args__ = (
        Index("ix_account_balances_account_id", "account_id"),
        Index("ix_account_balances_period_id", "period_id"),
        UniqueConstraint(
            "account_id",
            "period_id",
            name="uq_account_balances_account_period",
        ),
    )

    @classmethod
    def create(
        cls,
        account_id: UUID,
        period_id: UUID,
        opening_balance: Money = Decimal(0),
        **kwargs: Any,
    ) -> AccountBalance:
        """Create a new account balance instance."""
        return cls(
            account_id=account_id,
            period_id=period_id,
            opening_balance=opening_balance,
            closing_balance=opening_balance,
            **kwargs,
        )

    def update_balance(self, debits: Money, credits: Money) -> None:
        """Update the balance with period transactions.

        Net change direction depends on the account's normal balance side:
        debit-normal accounts (assets, expenses) increase with debits;
        credit-normal accounts (liabilities, equity, revenue) increase with
        credits. Requires `account` to be loaded.
        """
        self.total_debits = debits
        self.total_credits = credits
        if self.account.is_debit_account():
            net_change = debits - credits
        else:
            net_change = credits - debits
        self.closing_balance = self.opening_balance + net_change

    def __repr__(self) -> str:
        return f"<AccountBalance(account={self.account_id}, closing={self.closing_balance})>"


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique entry identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    period_id: Mapped[UUID] = mapped_column(
        ForeignKey("financial_periods.id", ondelete="CASCADE"),
        nullable=False,
        doc="Financial period ID",
    )
    entry_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Entry number, unique per organization",
    )
    entry_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Entry date",
    )
    status: Mapped[JournalEntryStatus] = mapped_column(
        SQLEnum(JournalEntryStatus),
        default=JournalEntryStatus.DRAFT,
        nullable=False,
        doc="Entry status",
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Entry description",
    )
    reference_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        doc="Reference type",
    )
    reference_id: Mapped[Optional[UUID]] = mapped_column(
        nullable=True,
        doc="Reference document ID",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who created the entry",
    )
    posted_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who posted the entry",
    )
    posted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Posting timestamp",
    )
    reversed_entry_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("journal_entries.id", ondelete="SET NULL"),
        nullable=True,
        doc="ID of the reversing entry",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    period: Mapped["FinancialPeriod"] = relationship(
        back_populates="journal_entries",
        lazy="selectin",
    )
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    posted_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[posted_by],
        lazy="selectin",
        viewonly=True,
    )
    reversed_entry: Mapped[Optional["JournalEntry"]] = relationship(
        foreign_keys=[reversed_entry_id],
        remote_side=[id],
        lazy="selectin",
        viewonly=True,
    )
    lines: Mapped[list["JournalEntryLine"]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_journal_entries_organization_id", "organization_id"),
        Index("ix_journal_entries_period_id", "period_id"),
        Index("ix_journal_entries_entry_number", "entry_number"),
        Index("ix_journal_entries_status", "status"),
        Index("ix_journal_entries_entry_date", "entry_date"),
        Index("ix_journal_entries_reference_type", "reference_type"),
        Index("ix_journal_entries_reference_id", "reference_id"),
        Index("ix_journal_entries_created_at", "created_at"),
        Index("ix_journal_entries_org_status", "organization_id", "status"),
        UniqueConstraint(
            "organization_id",
            "entry_number",
            name="uq_journal_entries_org_entry_number",
        ),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        period_id: UUID,
        entry_number: str,
        description: str,
        **kwargs: Any,
    ) -> JournalEntry:
        """Create a new journal entry instance."""
        return cls(
            organization_id=organization_id,
            period_id=period_id,
            entry_number=entry_number,
            description=description.strip(),
            **kwargs,
        )

    def post(self, posted_by: UUID) -> None:
        """Post the journal entry."""
        self.status = JournalEntryStatus.POSTED
        self.posted_by = posted_by
        self.posted_at = utc_now()

    def cancel(self) -> None:
        """Cancel the journal entry."""
        self.status = JournalEntryStatus.CANCELLED

    def reverse(self, reversed_entry_id: UUID) -> None:
        """Mark the entry as reversed."""
        self.status = JournalEntryStatus.REVERSED
        self.reversed_entry_id = reversed_entry_id

    def is_balanced(self) -> bool:
        """Check if the entry is balanced (total debits = total credits)."""
        total_debits = sum((line.debit for line in self.lines), Decimal(0))
        total_credits = sum((line.credit for line in self.lines), Decimal(0))
        return total_debits == total_credits

    def get_total_debits(self) -> Decimal:
        """Get total debits for the entry."""
        return sum((line.debit for line in self.lines), Decimal(0))

    def get_total_credits(self) -> Decimal:
        """Get total credits for the entry."""
        return sum((line.credit for line in self.lines), Decimal(0))

    def __repr__(self) -> str:
        return f"<JournalEntry(id={self.id}, number={self.entry_number})>"


class JournalEntryLine(Base):
    __tablename__ = "journal_entry_lines"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique line identifier",
    )
    entry_id: Mapped[UUID] = mapped_column(
        ForeignKey("journal_entries.id", ondelete="CASCADE"),
        nullable=False,
        doc="Journal entry ID",
    )
    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        doc="Account ID",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Line description",
    )
    debit: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Debit amount",
    )
    credit: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Credit amount",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    entry: Mapped["JournalEntry"] = relationship(back_populates="lines", lazy="selectin")
    account: Mapped["Account"] = relationship(
        back_populates="journal_lines",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_journal_entry_lines_entry_id", "entry_id"),
        Index("ix_journal_entry_lines_account_id", "account_id"),
        CheckConstraint(
            "debit >= 0 AND credit >= 0",
            name="ck_journal_entry_lines_nonnegative",
        ),
        CheckConstraint(
            "NOT (debit > 0 AND credit > 0)",
            name="ck_journal_entry_lines_single_side",
        ),
    )

    @classmethod
    def create(
        cls,
        entry_id: UUID,
        account_id: UUID,
        debit: Money = Decimal(0),
        credit: Money = Decimal(0),
        **kwargs: Any,
    ) -> JournalEntryLine:
        """Create a new journal entry line instance."""
        return cls(
            entry_id=entry_id,
            account_id=account_id,
            debit=debit,
            credit=credit,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<JournalEntryLine(account={self.account_id}, debit={self.debit}, credit={self.credit})>"


class Receivable(Base):

    __tablename__ = "receivables"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique receivable identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Customer ID",
    )
    invoice_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
        doc="Invoice ID (optional)",
    )
    reference_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Reference number",
    )
    amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Total amount",
    )
    amount_paid: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Amount paid",
    )
    balance: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Remaining balance",
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Due date",
    )
    status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus),
        default=PaymentStatus.PENDING,
        nullable=False,
        doc="Payment status",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who recorded the receivable",
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        doc="Optimistic concurrency version",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    customer: Mapped["Customer"] = relationship(lazy="selectin")
    invoice: Mapped["Invoice"] = relationship(lazy="selectin", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    payments: Mapped[list["ReceivablePayment"]] = relationship(
        back_populates="receivable",
        cascade="all, delete-orphan",
        primaryjoin="and_(Receivable.id == ReceivablePayment.receivable_id, Receivable.organization_id == ReceivablePayment.organization_id)",
        foreign_keys="[ReceivablePayment.receivable_id, ReceivablePayment.organization_id]",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_receivables_organization_id", "organization_id"),
        Index("ix_receivables_customer_id", "customer_id"),
        Index("ix_receivables_invoice_id", "invoice_id"),
        Index("ix_receivables_reference_number", "reference_number"),
        Index("ix_receivables_status", "status"),
        Index("ix_receivables_due_date", "due_date"),
        Index("ix_receivables_created_at", "created_at"),
        Index("ix_receivables_org_status", "organization_id", "status"),
        UniqueConstraint(
            "organization_id",
            "reference_number",
            name="uq_receivables_org_reference_number",
        ),
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_receivables_org_id",
        ),
        CheckConstraint("amount > 0", name="ck_receivables_amount_positive"),
        CheckConstraint(
            "amount_paid >= 0 AND balance >= 0",
            name="ck_receivables_nonnegative",
        ),
        CheckConstraint(
            "amount_paid <= amount AND balance <= amount AND amount_paid + balance = amount",
            name="ck_receivables_payment_balance_consistent",
        ),
    )

    __mapper_args__ = {"version_id_col": version}

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        customer_id: UUID,
        reference_number: str,
        amount: Money,
        **kwargs: Any,
    ) -> Receivable:
        """Create a new receivable instance."""
        return cls(
            organization_id=organization_id,
            customer_id=customer_id,
            reference_number=reference_number,
            amount=amount,
            balance=amount,
            **kwargs,
        )

    def record_payment(self, amount: Money) -> None:
        """Record a payment against the receivable."""
        if amount <= 0:
            raise ValueError("Payment amount must be positive")
        if amount > self.balance:
            raise ValueError(f"Payment amount {amount} exceeds balance {self.balance}")

        self.amount_paid += amount
        self.balance -= amount

        if self.balance == 0:
            self.status = PaymentStatus.PAID
        else:
            self.status = PaymentStatus.PARTIALLY_PAID

    def is_overdue(self) -> bool:
        """Check if the receivable is overdue."""
        if self.status in [PaymentStatus.PAID, PaymentStatus.CANCELLED]:
            return False
        if self.due_date is None:
            return False
        return utc_now() > self.due_date

    def __repr__(self) -> str:
        return f"<Receivable(id={self.id}, ref={self.reference_number}, balance={self.balance})>"


class ReceivablePayment(Base):
    __tablename__ = "receivable_payments"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique payment identifier",
    )
    receivable_id: Mapped[UUID] = mapped_column(
        ForeignKey("receivables.id", ondelete="CASCADE"),
        nullable=False,
        doc="Receivable ID",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    payment_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Payment number, unique per organization",
    )
    payment_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Payment date",
    )
    amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Payment amount",
    )
    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod),
        default=PaymentMethod.BANK_TRANSFER,
        nullable=False,
        doc="Payment method",
    )
    reference_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Reference number",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who recorded the payment",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    receivable: Mapped["Receivable"] = relationship(
        back_populates="payments",
        primaryjoin="and_(ReceivablePayment.receivable_id == Receivable.id, ReceivablePayment.organization_id == Receivable.organization_id)",
        foreign_keys="[ReceivablePayment.receivable_id, ReceivablePayment.organization_id]",
        lazy="selectin",
    )
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )

    __table_args__ = (
        Index("ix_receivable_payments_receivable_id", "receivable_id"),
        Index("ix_receivable_payments_organization_id", "organization_id"),
        Index("ix_receivable_payments_payment_number", "payment_number"),
        Index("ix_receivable_payments_payment_date", "payment_date"),
        Index("ix_receivable_payments_created_at", "created_at"),
        UniqueConstraint(
            "organization_id",
            "payment_number",
            name="uq_receivable_payments_org_payment_number",
        ),
        ForeignKeyConstraint(
            ["organization_id", "receivable_id"],
            ["receivables.organization_id", "receivables.id"],
            ondelete="CASCADE",
            name="fk_receivable_payments_receivable_tenant_match",
        ),
        CheckConstraint("amount > 0", name="ck_receivable_payments_amount_positive"),
    )

    @classmethod
    def create(
        cls,
        receivable_id: UUID,
        organization_id: UUID,
        payment_number: str,
        amount: Money,
        **kwargs: Any,
    ) -> ReceivablePayment:
        """Create a new receivable payment instance."""
        return cls(
            receivable_id=receivable_id,
            organization_id=organization_id,
            payment_number=payment_number,
            amount=amount,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<ReceivablePayment(id={self.id}, number={self.payment_number}, amount={self.amount})>"


class Payable(Base):
    __tablename__ = "payables"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique payable identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    supplier_id: Mapped[UUID] = mapped_column(
        ForeignKey("suppliers.id", ondelete="CASCADE"),
        nullable=False,
        doc="Supplier ID",
    )
    purchase_order_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="SET NULL"),
        nullable=True,
        doc="Purchase order ID (optional)",
    )
    reference_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Reference number",
    )
    amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Total amount",
    )
    amount_paid: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Amount paid",
    )
    balance: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        default=0,
        nullable=False,
        doc="Remaining balance",
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Due date",
    )
    status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus),
        default=PaymentStatus.PENDING,
        nullable=False,
        doc="Payment status",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who recorded the payable",
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        doc="Optimistic concurrency version",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    supplier: Mapped["Supplier"] = relationship(lazy="selectin")
    purchase_order: Mapped["PurchaseOrder"] = relationship(lazy="selectin", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )
    payments: Mapped[list["PayablePayment"]] = relationship(
        back_populates="payable",
        cascade="all, delete-orphan",
        primaryjoin="and_(Payable.id == PayablePayment.payable_id, Payable.organization_id == PayablePayment.organization_id)",
        foreign_keys="[PayablePayment.payable_id, PayablePayment.organization_id]",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_payables_organization_id", "organization_id"),
        Index("ix_payables_supplier_id", "supplier_id"),
        Index("ix_payables_purchase_order_id", "purchase_order_id"),
        Index("ix_payables_reference_number", "reference_number"),
        Index("ix_payables_status", "status"),
        Index("ix_payables_due_date", "due_date"),
        Index("ix_payables_created_at", "created_at"),
        Index("ix_payables_org_status", "organization_id", "status"),
        UniqueConstraint(
            "organization_id",
            "reference_number",
            name="uq_payables_org_reference_number",
        ),
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_payables_org_id",
        ),
        CheckConstraint("amount > 0", name="ck_payables_amount_positive"),
        CheckConstraint(
            "amount_paid >= 0 AND balance >= 0",
            name="ck_payables_nonnegative",
        ),
        CheckConstraint(
            "amount_paid <= amount AND balance <= amount AND amount_paid + balance = amount",
            name="ck_payables_payment_balance_consistent",
        ),
    )

    __mapper_args__ = {"version_id_col": version}

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        supplier_id: UUID,
        reference_number: str,
        amount: Money,
        **kwargs: Any,
    ) -> Payable:
        """Create a new payable instance."""
        return cls(
            organization_id=organization_id,
            supplier_id=supplier_id,
            reference_number=reference_number,
            amount=amount,
            balance=amount,
            **kwargs,
        )

    def record_payment(self, amount: Money) -> None:
        """Record a payment against the payable."""
        if amount <= 0:
            raise ValueError("Payment amount must be positive")
        if amount > self.balance:
            raise ValueError(f"Payment amount {amount} exceeds balance {self.balance}")

        self.amount_paid += amount
        self.balance -= amount

        if self.balance == 0:
            self.status = PaymentStatus.PAID
        else:
            self.status = PaymentStatus.PARTIALLY_PAID

    def is_overdue(self) -> bool:
        """Check if the payable is overdue."""
        if self.status in [PaymentStatus.PAID, PaymentStatus.CANCELLED]:
            return False
        if self.due_date is None:
            return False
        return utc_now() > self.due_date

    def __repr__(self) -> str:
        return f"<Payable(id={self.id}, ref={self.reference_number}, balance={self.balance})>"


class PayablePayment(Base):
    __tablename__ = "payable_payments"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique payment identifier",
    )
    payable_id: Mapped[UUID] = mapped_column(
        ForeignKey("payables.id", ondelete="CASCADE"),
        nullable=False,
        doc="Payable ID",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    payment_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Payment number, unique per organization",
    )
    payment_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Payment date",
    )
    amount: Mapped[Money] = mapped_column(
        Numeric(19, 4),
        nullable=False,
        doc="Payment amount",
    )
    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod),
        default=PaymentMethod.BANK_TRANSFER,
        nullable=False,
        doc="Payment method",
    )
    reference_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Reference number",
    )
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Additional notes",
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="User who recorded the payment",
    )
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    payable: Mapped["Payable"] = relationship(
        back_populates="payments",
        primaryjoin="and_(PayablePayment.payable_id == Payable.id, PayablePayment.organization_id == Payable.organization_id)",
        foreign_keys="[PayablePayment.payable_id, PayablePayment.organization_id]",
        lazy="selectin",
    )
    organization: Mapped["Organization"] = relationship(lazy="selectin", viewonly=True)
    created_by_user: Mapped[Optional["User"]] = relationship(
        foreign_keys=[created_by],
        lazy="selectin",
        viewonly=True,
    )

    __table_args__ = (
        Index("ix_payable_payments_payable_id", "payable_id"),
        Index("ix_payable_payments_organization_id", "organization_id"),
        Index("ix_payable_payments_payment_number", "payment_number"),
        Index("ix_payable_payments_payment_date", "payment_date"),
        Index("ix_payable_payments_created_at", "created_at"),
        UniqueConstraint(
            "organization_id",
            "payment_number",
            name="uq_payable_payments_org_payment_number",
        ),
        ForeignKeyConstraint(
            ["organization_id", "payable_id"],
            ["payables.organization_id", "payables.id"],
            ondelete="CASCADE",
            name="fk_payable_payments_payable_tenant_match",
        ),
        CheckConstraint("amount > 0", name="ck_payable_payments_amount_positive"),
    )

    @classmethod
    def create(
        cls,
        payable_id: UUID,
        organization_id: UUID,
        payment_number: str,
        amount: Money,
        **kwargs: Any,
    ) -> PayablePayment:
        """Create a new payable payment instance."""
        return cls(
            payable_id=payable_id,
            organization_id=organization_id,
            payment_number=payment_number,
            amount=amount,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<PayablePayment(id={self.id}, number={self.payment_number}, amount={self.amount})>"
