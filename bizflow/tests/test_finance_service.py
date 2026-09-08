from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.enums import FinancialPeriodStatus, JournalEntryStatus
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.modules.finance.service import FinanceService


class FakeSession:
    def __init__(self) -> None:
        self.added = []
        self.flush_count = 0

    def add(self, obj) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        self.flush_count += 1


class FakeEntry(SimpleNamespace):
    def is_balanced(self) -> bool:
        total_debits = sum((line.debit for line in self.lines), Decimal(0))
        total_credits = sum((line.credit for line in self.lines), Decimal(0))
        return total_debits == total_credits

    def post(self, posted_by: UUID) -> None:
        self.status = JournalEntryStatus.POSTED
        self.posted_by = posted_by

    def cancel(self) -> None:
        self.status = JournalEntryStatus.CANCELLED


class FakeAccountRepository:
    def __init__(self, accounts: dict[UUID, SimpleNamespace]) -> None:
        self.accounts = accounts
        self.deleted = None

    async def get_by_id(self, account_id: UUID, organization_id: UUID):
        account = self.accounts.get(account_id)
        if account and account.organization_id == organization_id:
            return account
        return None

    async def get_by_id_or_raise(self, account_id: UUID, organization_id: UUID):
        account = await self.get_by_id(account_id, organization_id)
        if account is None:
            raise ResourceNotFoundError("Account", str(account_id))
        return account

    async def get_by_code(self, organization_id: UUID, code: str):
        for account in self.accounts.values():
            if account.organization_id == organization_id and account.code == code:
                return account
        return None

    async def create(self, **kwargs):
        account = SimpleNamespace(id=uuid4(), children=[], **kwargs)
        self.accounts[account.id] = account
        return account

    async def update(self, account, **kwargs):
        for key, value in kwargs.items():
            setattr(account, key, value)
        return account

    async def delete(self, account) -> None:
        self.deleted = account

    async def get_ids_by_organization(self, organization_id: UUID) -> list[UUID]:
        return [
            account.id
            for account in self.accounts.values()
            if account.organization_id == organization_id
        ]


class FakePeriodRepository:
    def __init__(self, periods: dict[UUID, SimpleNamespace]) -> None:
        self.periods = periods
        self.overlap = False

    async def has_overlap(self, organization_id: UUID, start_date, end_date) -> bool:
        return self.overlap

    async def create(self, **kwargs):
        period = SimpleNamespace(id=uuid4(), status=FinancialPeriodStatus.OPEN, **kwargs)
        self.periods[period.id] = period
        return period

    async def get_by_id(self, period_id: UUID, organization_id: UUID):
        period = self.periods.get(period_id)
        if period and period.organization_id == organization_id:
            return period
        return None

    async def get_by_id_or_raise(self, period_id: UUID, organization_id: UUID):
        period = await self.get_by_id(period_id, organization_id)
        if period is None:
            raise ResourceNotFoundError("FinancialPeriod", str(period_id))
        return period

    async def get_by_organization(self, organization_id: UUID):
        return [
            period for period in self.periods.values()
            if period.organization_id == organization_id
        ], 0

    async def get_current(self, organization_id: UUID):
        for period in self.periods.values():
            if period.organization_id == organization_id and period.status == FinancialPeriodStatus.OPEN:
                return period
        return None


class FakeJournalRepository:
    def __init__(self, entries: dict[UUID, FakeEntry] | None = None) -> None:
        self.entries = entries or {}
        self.created_kwargs = None

    async def create(self, **kwargs):
        self.created_kwargs = kwargs
        entry = FakeEntry(id=uuid4(), status=JournalEntryStatus.DRAFT, lines=[], **kwargs)
        self.entries[entry.id] = entry
        return entry

    async def get_by_id_or_raise(self, entry_id: UUID, organization_id: UUID):
        entry = self.entries.get(entry_id)
        if entry is None or entry.organization_id != organization_id:
            raise ResourceNotFoundError("JournalEntry", str(entry_id))
        return entry

    async def get_by_period(self, period_id: UUID, limit: int = 100, offset: int = 0, status=None):
        entries = [
            entry for entry in self.entries.values()
            if entry.period_id == period_id and (status is None or entry.status == status)
        ]
        return entries[offset:offset + limit], len(entries)


class FakeBalanceRepository:
    def __init__(self, balances: dict[tuple[UUID, UUID], SimpleNamespace] | None = None) -> None:
        self.balances = balances or {}
        self.created = []

    async def get_by_account_period(self, account_id: UUID, period_id: UUID):
        return self.balances.get((account_id, period_id))

    async def create(self, **kwargs):
        balance = SimpleNamespace(
            total_debits=Decimal(0),
            total_credits=Decimal(0),
            closing_balance=kwargs["opening_balance"],
            **kwargs,
        )
        self.balances[(balance.account_id, balance.period_id)] = balance
        self.created.append(balance)
        return balance

    async def get_by_period(self, period_id: UUID, limit: int = 100, offset: int = 0):
        balances = [b for (_account_id, pid), b in self.balances.items() if pid == period_id]
        return balances[offset:offset + limit], len(balances)


class FakeCustomerRepository:
    def __init__(self, customers: dict[UUID, SimpleNamespace]) -> None:
        self.customers = customers

    async def get_by_id_or_raise(self, customer_id: UUID, organization_id: UUID):
        customer = self.customers.get(customer_id)
        if customer is None or customer.organization_id != organization_id:
            raise ResourceNotFoundError("Customer", str(customer_id))
        return customer


class FakeInvoiceRepository:
    def __init__(self, invoices: dict[UUID, SimpleNamespace]) -> None:
        self.invoices = invoices

    async def get_by_id(self, invoice_id: UUID):
        return self.invoices.get(invoice_id)


class FakeReceivableRepository:
    async def create(self, **kwargs):
        return SimpleNamespace(id=uuid4(), balance=kwargs["amount"], **kwargs)


def build_service() -> FinanceService:
    return FinanceService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_journal_entry_rejects_cross_tenant_account() -> None:
    organization_id = uuid4()
    period_id = uuid4()
    account_id = uuid4()
    service = build_service()
    service._period_repo = FakePeriodRepository(
        {
            period_id: SimpleNamespace(
                id=period_id,
                organization_id=organization_id,
                status=FinancialPeriodStatus.OPEN,
            )
        }
    )
    service._account_repo = FakeAccountRepository(
        {
            account_id: SimpleNamespace(
                id=account_id,
                organization_id=uuid4(),
                is_active=True,
            )
        }
    )

    with pytest.raises(ResourceNotFoundError):
        await service.create_journal_entry(
            organization_id=organization_id,
            period_id=period_id,
            description="Cross-tenant test",
            lines=[
                {"account_id": account_id, "debit": Decimal("10"), "credit": Decimal(0)},
                {"account_id": uuid4(), "debit": Decimal(0), "credit": Decimal("10")},
            ],
        )


@pytest.mark.asyncio
async def test_create_journal_entry_attaches_lines_before_balance_check_and_keeps_metadata() -> None:
    organization_id = uuid4()
    period_id = uuid4()
    debit_account_id = uuid4()
    credit_account_id = uuid4()
    service = build_service()
    service._period_repo = FakePeriodRepository(
        {
            period_id: SimpleNamespace(
                id=period_id,
                organization_id=organization_id,
                status=FinancialPeriodStatus.OPEN,
            )
        }
    )
    service._account_repo = FakeAccountRepository(
        {
            debit_account_id: SimpleNamespace(
                id=debit_account_id,
                organization_id=organization_id,
                is_active=True,
            ),
            credit_account_id: SimpleNamespace(
                id=credit_account_id,
                organization_id=organization_id,
                is_active=True,
            ),
        }
    )
    journal_repo = FakeJournalRepository()
    service._journal_repo = journal_repo

    entry = await service.create_journal_entry(
        organization_id=organization_id,
        period_id=period_id,
        description="Balanced entry",
        lines=[
            {"account_id": debit_account_id, "debit": Decimal("25"), "credit": Decimal(0)},
            {"account_id": credit_account_id, "debit": Decimal(0), "credit": Decimal("25")},
        ],
        extra_metadata={"source": "manual"},
    )

    assert entry.is_balanced() is True
    assert len(entry.lines) == 2
    assert journal_repo.created_kwargs["extra_metadata"] == {"source": "manual"}


@pytest.mark.asyncio
async def test_post_journal_entry_respects_credit_normal_balance_direction() -> None:
    organization_id = uuid4()
    period_id = uuid4()
    account_id = uuid4()
    debit_account_id = uuid4()
    account = SimpleNamespace(
        id=account_id,
        organization_id=organization_id,
        code="4000",
        is_debit_account=lambda: False,
    )
    debit_account = SimpleNamespace(
        id=debit_account_id,
        organization_id=organization_id,
        code="1000",
        is_debit_account=lambda: True,
    )
    line = SimpleNamespace(account_id=account_id, debit=Decimal(0), credit=Decimal("100"), account=account)
    debit_line = SimpleNamespace(
        account_id=debit_account_id,
        debit=Decimal("100"),
        credit=Decimal(0),
        account=debit_account,
    )
    entry_id = uuid4()
    entry = FakeEntry(
        id=entry_id,
        organization_id=organization_id,
        period_id=period_id,
        status=JournalEntryStatus.DRAFT,
        lines=[line, debit_line],
    )
    balance = SimpleNamespace(
        account_id=account_id,
        period_id=period_id,
        opening_balance=Decimal("10"),
        total_debits=Decimal(0),
        total_credits=Decimal(0),
        closing_balance=Decimal("10"),
    )
    debit_balance = SimpleNamespace(
        account_id=debit_account_id,
        period_id=period_id,
        opening_balance=Decimal("20"),
        total_debits=Decimal(0),
        total_credits=Decimal(0),
        closing_balance=Decimal("20"),
    )
    service = build_service()
    service._journal_repo = FakeJournalRepository({entry_id: entry})
    service._period_repo = FakePeriodRepository(
        {
            period_id: SimpleNamespace(
                id=period_id,
                organization_id=organization_id,
                status=FinancialPeriodStatus.OPEN,
            )
        }
    )
    service._account_repo = FakeAccountRepository({account_id: account, debit_account_id: debit_account})
    service._balance_repo = FakeBalanceRepository({
        (account_id, period_id): balance,
        (debit_account_id, period_id): debit_balance,
    })

    await service.post_journal_entry(
        organization_id=organization_id,
        entry_id=entry_id,
        posted_by=uuid4(),
    )

    assert balance.total_credits == Decimal("100")
    assert balance.closing_balance == Decimal("110")
    assert debit_balance.total_debits == Decimal("100")
    assert debit_balance.closing_balance == Decimal("120")


@pytest.mark.asyncio
async def test_create_receivable_validates_invoice_customer_and_organization() -> None:
    organization_id = uuid4()
    customer_id = uuid4()
    invoice_id = uuid4()
    service = build_service()
    service._customer_repo = FakeCustomerRepository(
        {
            customer_id: SimpleNamespace(
                id=customer_id,
                organization_id=organization_id,
            )
        }
    )
    service._invoice_repo = FakeInvoiceRepository(
        {
            invoice_id: SimpleNamespace(
                id=invoice_id,
                organization_id=organization_id,
                customer_id=uuid4(),
            )
        }
    )
    service._receivable_repo = FakeReceivableRepository()

    with pytest.raises(ValidationError):
        await service.create_receivable(
            organization_id=organization_id,
            customer_id=customer_id,
            invoice_id=invoice_id,
            reference_number="INV-1",
            amount=Decimal("50"),
        )
