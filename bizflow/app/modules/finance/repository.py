"""Finance module repository layer.

Provides data access operations for finance entities with optimized queries.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.core.logging import get_logger
from app.common.utils import utc_now
from app.modules.finance.models import (
    Account,
    AccountBalance,
    JournalEntry,
    JournalEntryLine,
    FinancialPeriod,
    Receivable,
    Payable,
)
from app.common.enums import (
    AccountType,
    JournalEntryStatus,
    PaymentStatus,
    FinancialPeriodStatus,
)

logger = get_logger(__name__)

# Hard ceiling on page size so a caller can't force an unbounded scan/result set.
MAX_PAGE_SIZE = 500


def _clamp_limit(limit: int) -> int:
    """Clamp a caller-supplied limit into a safe range."""
    return max(1, min(limit, MAX_PAGE_SIZE))


class AccountRepository:
    """Repository for Account database operations."""

    # Fields callers may update directly. Anything with business rules
    # attached (organization_id, code uniqueness, hierarchy) goes through
    # a dedicated method instead of the generic update().
    _UPDATABLE_FIELDS = frozenset(
        {"name", "description", "is_active", "extra_metadata"}
    )

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Account:
        """Create a new account."""
        account = Account.create(**kwargs)
        self._session.add(account)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            logger.warning("account_create_conflict", code=kwargs.get("code"))
            raise ConflictError(
                "Account", f"code '{kwargs.get('code')}' already exists in this organization"
            ) from exc
        logger.info("account_created", account_id=str(account.id))
        return account

    async def get_by_id(self, account_id: UUID, organization_id: UUID) -> Optional[Account]:
        """Get an account by ID, scoped to the owning organization."""
        stmt = select(Account).where(
            Account.id == account_id,
            Account.organization_id == organization_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, account_id: UUID, organization_id: UUID) -> Account:
        """Get an account by ID or raise ResourceNotFoundError."""
        account = await self.get_by_id(account_id, organization_id)
        if account is None:
            raise ResourceNotFoundError("Account", str(account_id))
        return account

    async def get_by_code(self, organization_id: UUID, code: str) -> Optional[Account]:
        """Get an account by code."""
        stmt = select(Account).where(
            Account.organization_id == organization_id,
            Account.code == code,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        account_type: Optional[AccountType] = None,
        is_active: Optional[bool] = None,
        parent_id: Optional[UUID] = None,
    ) -> Tuple[list[Account], int]:
        """Get accounts for an organization with filters."""
        limit = _clamp_limit(limit)
        conditions = [Account.organization_id == organization_id]

        if account_type:
            conditions.append(Account.account_type == account_type)
        if is_active is not None:
            conditions.append(Account.is_active == is_active)
        if parent_id is not None:
            conditions.append(Account.parent_id == parent_id)

        count_stmt = select(func.count()).select_from(Account).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Account)
            .where(and_(*conditions))
            .options(selectinload(Account.children))
            .offset(offset)
            .limit(limit)
            .order_by(Account.code)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_ids_by_organization(self, organization_id: UUID) -> list[UUID]:
        """Get all account IDs for a tenant without page-size truncation."""
        stmt = select(Account.id).where(Account.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_tree(self, organization_id: UUID) -> list[Account]:
        """Get the account tree for an organization."""
        stmt = (
            select(Account)
            .where(
                Account.organization_id == organization_id,
                Account.parent_id.is_(None),
                Account.is_active.is_(True),
            )
            .options(selectinload(Account.children))
            .order_by(Account.code)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, account: Account, **kwargs: Any) -> Account:
        """Update an account's non-structural fields.

        Use dedicated operations (re-parenting, code changes) for anything
        that affects the account hierarchy or uniqueness constraints.
        """
        for key, value in kwargs.items():
            if key in self._UPDATABLE_FIELDS:
                setattr(account, key, value)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("Account", str(account.id)) from exc
        logger.info("account_updated", account_id=str(account.id))
        return account

    async def has_activity(self, account_id: UUID) -> bool:
        """Check whether an account has journal lines or balances recorded
        against it. Accounts with activity should be deactivated
        (is_active=False) rather than deleted, to preserve the audit trail.
        """
        lines_stmt = select(func.count()).select_from(JournalEntryLine).where(
            JournalEntryLine.account_id == account_id
        )
        balances_stmt = select(func.count()).select_from(AccountBalance).where(
            AccountBalance.account_id == account_id
        )
        line_count = await self._session.scalar(lines_stmt) or 0
        if line_count > 0:
            return True
        balance_count = await self._session.scalar(balances_stmt) or 0
        return balance_count > 0

    async def delete(self, account: Account) -> None:
        """Delete an account.

        Refuses to delete an account that has ever been posted against or
        has recorded balances — deactivate it instead. Child accounts are
        left in place (parent_id is set NULL by the DB) rather than
        cascade-deleted.
        """
        if await self.has_activity(account.id):
            raise ConflictError(
                "Account",
                f"{account.id} has journal activity and cannot be deleted; deactivate it instead",
            )
        await self._session.delete(account)
        await self._session.flush()
        logger.info("account_deleted", account_id=str(account.id))


class FinancialPeriodRepository:
    """Repository for FinancialPeriod database operations."""

    _UPDATABLE_FIELDS = frozenset({"name", "extra_metadata"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> FinancialPeriod:
        """Create a new financial period."""
        period = FinancialPeriod.create(**kwargs)
        self._session.add(period)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "FinancialPeriod", f"name '{kwargs.get('name')}' already exists in this organization"
            ) from exc
        logger.info("financial_period_created", period_id=str(period.id))
        return period

    async def get_by_id(self, period_id: UUID, organization_id: UUID) -> Optional[FinancialPeriod]:
        """Get a period by ID, scoped to the owning organization."""
        stmt = select(FinancialPeriod).where(
            FinancialPeriod.id == period_id,
            FinancialPeriod.organization_id == organization_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, period_id: UUID, organization_id: UUID) -> FinancialPeriod:
        """Get a period by ID or raise ResourceNotFoundError."""
        period = await self.get_by_id(period_id, organization_id)
        if period is None:
            raise ResourceNotFoundError("FinancialPeriod", str(period_id))
        return period

    async def get_current(self, organization_id: UUID) -> Optional[FinancialPeriod]:
        """Get the current open period.

        Uses order_by + first() rather than scalar_one_or_none() because
        nothing in the schema currently prevents overlapping OPEN periods
        for the same organization (no exclusion constraint) — this should
        degrade gracefully on messy data rather than raising.
        """
        now = utc_now()
        stmt = (
            select(FinancialPeriod)
            .where(
                FinancialPeriod.organization_id == organization_id,
                FinancialPeriod.start_date <= now,
                FinancialPeriod.end_date >= now,
                FinancialPeriod.status == FinancialPeriodStatus.OPEN,
            )
            .order_by(FinancialPeriod.start_date.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[FinancialPeriodStatus] = None,
    ) -> Tuple[list[FinancialPeriod], int]:
        """Get periods for an organization with filters."""
        limit = _clamp_limit(limit)
        conditions = [FinancialPeriod.organization_id == organization_id]

        if status:
            conditions.append(FinancialPeriod.status == status)

        count_stmt = select(func.count()).select_from(FinancialPeriod).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(FinancialPeriod)
            .where(and_(*conditions))
            .offset(offset)
            .limit(limit)
            .order_by(FinancialPeriod.start_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def has_overlap(
        self,
        organization_id: UUID,
        start_date: Any,
        end_date: Any,
    ) -> bool:
        """Check whether a proposed period overlaps any existing tenant period."""
        stmt = select(
            func.count()
        ).select_from(FinancialPeriod).where(
            FinancialPeriod.organization_id == organization_id,
            FinancialPeriod.start_date < end_date,
            FinancialPeriod.end_date > start_date,
        )
        return bool(await self._session.scalar(stmt))

    async def update(self, period: FinancialPeriod, **kwargs: Any) -> FinancialPeriod:
        """Update a period's non-lifecycle fields.

        Use close()/lock()/unlock() on the model for status transitions —
        status is deliberately excluded here.
        """
        for key, value in kwargs.items():
            if key in self._UPDATABLE_FIELDS:
                setattr(period, key, value)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("FinancialPeriod", str(period.id)) from exc
        logger.info("financial_period_updated", period_id=str(period.id))
        return period


class JournalEntryRepository:
    """Repository for JournalEntry database operations."""

    _UPDATABLE_FIELDS = frozenset({"description", "reference_type", "reference_id", "extra_metadata"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> JournalEntry:
        """Create a new journal entry."""
        entry = JournalEntry.create(**kwargs)
        self._session.add(entry)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "JournalEntry",
                f"entry_number '{kwargs.get('entry_number')}' already exists in this organization",
            ) from exc
        logger.info("journal_entry_created", entry_id=str(entry.id))
        return entry

    async def get_by_id(self, entry_id: UUID, organization_id: UUID) -> Optional[JournalEntry]:
        """Get a journal entry by ID, scoped to the owning organization."""
        stmt = (
            select(JournalEntry)
            .where(
                JournalEntry.id == entry_id,
                JournalEntry.organization_id == organization_id,
            )
            .options(
                selectinload(JournalEntry.lines).selectinload(JournalEntryLine.account),
                selectinload(JournalEntry.period),
                selectinload(JournalEntry.created_by_user),
                selectinload(JournalEntry.posted_by_user),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, entry_id: UUID, organization_id: UUID) -> JournalEntry:
        """Get a journal entry by ID or raise ResourceNotFoundError."""
        entry = await self.get_by_id(entry_id, organization_id)
        if entry is None:
            raise ResourceNotFoundError("JournalEntry", str(entry_id))
        return entry

    async def get_by_number(self, organization_id: UUID, entry_number: str) -> Optional[JournalEntry]:
        """Get a journal entry by number within an organization.

        entry_number is unique per organization, not globally — this must
        always be scoped or it can raise MultipleResultsFound across tenants.
        """
        stmt = select(JournalEntry).where(
            JournalEntry.organization_id == organization_id,
            JournalEntry.entry_number == entry_number,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_period(
        self,
        period_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[JournalEntryStatus] = None,
    ) -> Tuple[list[JournalEntry], int]:
        """Get journal entries for a period."""
        limit = _clamp_limit(limit)
        conditions = [JournalEntry.period_id == period_id]

        if status:
            conditions.append(JournalEntry.status == status)

        count_stmt = select(func.count()).select_from(JournalEntry).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(JournalEntry)
            .where(and_(*conditions))
            .options(
                selectinload(JournalEntry.lines).selectinload(JournalEntryLine.account),
                selectinload(JournalEntry.created_by_user),
                selectinload(JournalEntry.posted_by_user),
            )
            .offset(offset)
            .limit(limit)
            .order_by(JournalEntry.entry_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_reference(
        self,
        organization_id: UUID,
        reference_type: str,
        reference_id: UUID,
    ) -> list[JournalEntry]:
        """Get journal entries by reference, scoped to an organization."""
        stmt = (
            select(JournalEntry)
            .where(
                JournalEntry.organization_id == organization_id,
                JournalEntry.reference_type == reference_type,
                JournalEntry.reference_id == reference_id,
            )
            .order_by(JournalEntry.entry_date.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, entry: JournalEntry, **kwargs: Any) -> JournalEntry:
        """Update a journal entry's editable fields.

        Use post()/cancel()/reverse() on the model for status transitions —
        posted entries generally shouldn't be edited at all; enforce that
        at the service layer before calling this.
        """
        for key, value in kwargs.items():
            if key in self._UPDATABLE_FIELDS:
                setattr(entry, key, value)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("JournalEntry", str(entry.id)) from exc
        logger.info("journal_entry_updated", entry_id=str(entry.id))
        return entry


class AccountBalanceRepository:
    """Repository for AccountBalance database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> AccountBalance:
        """Create a new account balance."""
        balance = AccountBalance.create(**kwargs)
        self._session.add(balance)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "AccountBalance",
                f"balance already exists for account {kwargs.get('account_id')} in period {kwargs.get('period_id')}",
            ) from exc
        return balance

    async def get_by_id(self, balance_id: UUID, organization_id: UUID) -> Optional[AccountBalance]:
        """Get an account balance by ID, scoped to the owning organization
        (AccountBalance has no organization_id of its own, so this joins
        through Account)."""
        stmt = (
            select(AccountBalance)
            .join(Account, AccountBalance.account_id == Account.id)
            .where(
                AccountBalance.id == balance_id,
                Account.organization_id == organization_id,
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_account_period(
        self,
        account_id: UUID,
        period_id: UUID,
    ) -> Optional[AccountBalance]:
        """Get account balance for a specific period."""
        stmt = select(AccountBalance).where(
            AccountBalance.account_id == account_id,
            AccountBalance.period_id == period_id,
        ).options(selectinload(AccountBalance.account))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        account_id: UUID,
        period_id: UUID,
        opening_balance: Decimal = Decimal(0),
    ) -> AccountBalance:
        """Get existing balance or create a new one."""
        balance = await self.get_by_account_period(account_id, period_id)
        if balance is None:
            balance = AccountBalance.create(
                account_id=account_id,
                period_id=period_id,
                opening_balance=opening_balance,
            )
            self._session.add(balance)
            try:
                await self._session.flush()
            except IntegrityError as exc:
                # Lost a create race against another request — fetch the
                # row the other transaction just committed.
                await self._session.rollback()
                existing = await self.get_by_account_period(account_id, period_id)
                if existing is None:
                    raise ConflictError(
                        "AccountBalance", f"account {account_id} / period {period_id}"
                    ) from exc
                return existing
        return balance

    async def get_by_period(
        self,
        period_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[AccountBalance], int]:
        """Get all account balances for a period."""
        limit = _clamp_limit(limit)
        condition = AccountBalance.period_id == period_id

        count_stmt = select(func.count()).select_from(AccountBalance).where(condition)
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(AccountBalance)
            .where(condition)
            .options(selectinload(AccountBalance.account))
            .offset(offset)
            .limit(limit)
            .order_by(AccountBalance.account_id)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, balance: AccountBalance, **kwargs: Any) -> AccountBalance:
        """Update an account balance.

        Prefer balance.update_balance(debits, credits) on the model, which
        correctly applies the account's normal-balance sign — this method
        is for non-derived fields only (e.g. opening_balance corrections).
        """
        allowed = {"opening_balance", "extra_metadata"}
        for key, value in kwargs.items():
            if key in allowed:
                setattr(balance, key, value)
        await self._session.flush()
        return balance


class ReceivableRepository:
    """Repository for Receivable database operations."""

    _UPDATABLE_FIELDS = frozenset({"due_date", "notes", "extra_metadata"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Receivable:
        """Create a new receivable."""
        receivable = Receivable.create(**kwargs)
        self._session.add(receivable)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "Receivable",
                f"reference_number '{kwargs.get('reference_number')}' already exists in this organization",
            ) from exc
        logger.info("receivable_created", receivable_id=str(receivable.id))
        return receivable

    async def get_by_id(self, receivable_id: UUID, organization_id: UUID) -> Optional[Receivable]:
        """Get a receivable by ID, scoped to the owning organization."""
        stmt = select(Receivable).where(
            Receivable.id == receivable_id,
            Receivable.organization_id == organization_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, receivable_id: UUID, organization_id: UUID) -> Receivable:
        """Get a receivable by ID or raise ResourceNotFoundError."""
        receivable = await self.get_by_id(receivable_id, organization_id)
        if receivable is None:
            raise ResourceNotFoundError("Receivable", str(receivable_id))
        return receivable

    async def get_by_customer(
        self,
        customer_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_paid: bool = False,
    ) -> Tuple[list[Receivable], int]:
        """Get receivables for a customer."""
        limit = _clamp_limit(limit)
        conditions = [Receivable.customer_id == customer_id]
        if not include_paid:
            conditions.append(Receivable.status != PaymentStatus.PAID)

        count_stmt = select(func.count()).select_from(Receivable).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Receivable)
            .where(and_(*conditions))
            .options(selectinload(Receivable.customer))
            .offset(offset)
            .limit(limit)
            .order_by(Receivable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PaymentStatus] = None,
        customer_id: Optional[UUID] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
    ) -> Tuple[list[Receivable], int]:
        """Get receivables for an organization with filters."""
        limit = _clamp_limit(limit)
        conditions = [Receivable.organization_id == organization_id]

        if status:
            conditions.append(Receivable.status == status)
        if customer_id:
            conditions.append(Receivable.customer_id == customer_id)
        if start_date:
            conditions.append(Receivable.created_at >= start_date)
        if end_date:
            conditions.append(Receivable.created_at <= end_date)

        count_stmt = select(func.count()).select_from(Receivable).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Receivable)
            .where(and_(*conditions))
            .options(
                selectinload(Receivable.customer),
                selectinload(Receivable.payments),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Receivable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_overdue(self, organization_id: UUID) -> list[Receivable]:
        """Get overdue receivables."""
        now = utc_now()
        stmt = (
            select(Receivable)
            .where(
                Receivable.organization_id == organization_id,
                Receivable.due_date < now,
                Receivable.status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIALLY_PAID]),
            )
            .order_by(Receivable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, receivable: Receivable, **kwargs: Any) -> Receivable:
        """Update a receivable's non-financial fields.

        balance/amount_paid/status are deliberately excluded — go through
        receivable.record_payment() so the validation and status
        transitions in the model actually run. version is excluded too;
        SQLAlchemy's version_id_col manages that column itself.
        """
        for key, value in kwargs.items():
            if key in self._UPDATABLE_FIELDS:
                setattr(receivable, key, value)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("Receivable", str(receivable.id)) from exc
        logger.info("receivable_updated", receivable_id=str(receivable.id))
        return receivable

    async def record_payment(self, receivable: Receivable, amount: Decimal) -> Receivable:
        """Apply a payment to a receivable through the model's validated
        method, relying on version_id_col to detect concurrent updates."""
        receivable.record_payment(amount)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "Receivable", f"{receivable.id} was modified concurrently, retry the payment"
            ) from exc
        logger.info(
            "receivable_payment_recorded",
            receivable_id=str(receivable.id),
            amount=str(amount),
        )
        return receivable


class PayableRepository:
    """Repository for Payable database operations."""

    _UPDATABLE_FIELDS = frozenset({"due_date", "notes", "extra_metadata"})

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Payable:
        """Create a new payable."""
        payable = Payable.create(**kwargs)
        self._session.add(payable)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "Payable",
                f"reference_number '{kwargs.get('reference_number')}' already exists in this organization",
            ) from exc
        logger.info("payable_created", payable_id=str(payable.id))
        return payable

    async def get_by_id(self, payable_id: UUID, organization_id: UUID) -> Optional[Payable]:
        """Get a payable by ID, scoped to the owning organization."""
        stmt = select(Payable).where(
            Payable.id == payable_id,
            Payable.organization_id == organization_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, payable_id: UUID, organization_id: UUID) -> Payable:
        """Get a payable by ID or raise ResourceNotFoundError."""
        payable = await self.get_by_id(payable_id, organization_id)
        if payable is None:
            raise ResourceNotFoundError("Payable", str(payable_id))
        return payable

    async def get_by_supplier(
        self,
        supplier_id: UUID,
        limit: int = 100,
        offset: int = 0,
        include_paid: bool = False,
    ) -> Tuple[list[Payable], int]:
        """Get payables for a supplier."""
        limit = _clamp_limit(limit)
        conditions = [Payable.supplier_id == supplier_id]
        if not include_paid:
            conditions.append(Payable.status != PaymentStatus.PAID)

        count_stmt = select(func.count()).select_from(Payable).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Payable)
            .where(and_(*conditions))
            .options(selectinload(Payable.supplier))
            .offset(offset)
            .limit(limit)
            .order_by(Payable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PaymentStatus] = None,
        supplier_id: Optional[UUID] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
    ) -> Tuple[list[Payable], int]:
        """Get payables for an organization with filters."""
        limit = _clamp_limit(limit)
        conditions = [Payable.organization_id == organization_id]

        if status:
            conditions.append(Payable.status == status)
        if supplier_id:
            conditions.append(Payable.supplier_id == supplier_id)
        if start_date:
            conditions.append(Payable.created_at >= start_date)
        if end_date:
            conditions.append(Payable.created_at <= end_date)

        count_stmt = select(func.count()).select_from(Payable).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Payable)
            .where(and_(*conditions))
            .options(
                selectinload(Payable.supplier),
                selectinload(Payable.payments),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Payable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_overdue(self, organization_id: UUID) -> list[Payable]:
        """Get overdue payables."""
        now = utc_now()
        stmt = (
            select(Payable)
            .where(
                Payable.organization_id == organization_id,
                Payable.due_date < now,
                Payable.status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIALLY_PAID]),
            )
            .order_by(Payable.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, payable: Payable, **kwargs: Any) -> Payable:
        """Update a payable's non-financial fields.

        balance/amount_paid/status are deliberately excluded — go through
        payable.record_payment() so the validation and status transitions
        in the model actually run. version is excluded too; SQLAlchemy's
        version_id_col manages that column itself.
        """
        for key, value in kwargs.items():
            if key in self._UPDATABLE_FIELDS:
                setattr(payable, key, value)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError("Payable", str(payable.id)) from exc
        logger.info("payable_updated", payable_id=str(payable.id))
        return payable

    async def record_payment(self, payable: Payable, amount: Decimal) -> Payable:
        """Apply a payment to a payable through the model's validated
        method, relying on version_id_col to detect concurrent updates."""
        payable.record_payment(amount)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            raise ConflictError(
                "Payable", f"{payable.id} was modified concurrently, retry the payment"
            ) from exc
        logger.info("payable_payment_recorded", payable_id=str(payable.id), amount=str(amount))
        return payable
