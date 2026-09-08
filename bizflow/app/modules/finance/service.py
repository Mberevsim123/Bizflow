"""Finance module business logic layer.

Implements financial operations with double-entry bookkeeping,
period management, and audit trails.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import (
    AccountType,
    FinancialPeriodStatus,
    JournalEntryStatus,
    PaymentMethod,
    PaymentStatus,
)
from app.common.utils import utc_now
from app.core.exceptions import (
    ConflictError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.logging import get_logger
from app.modules.crm.repository import CustomerRepository, SupplierRepository
from app.modules.finance.models import (
    Account,
    FinancialPeriod,
    JournalEntry,
    JournalEntryLine,
    Payable,
    PayablePayment,
    Receivable,
    ReceivablePayment,
)
from app.modules.finance.repository import (
    AccountBalanceRepository,
    AccountRepository,
    FinancialPeriodRepository,
    JournalEntryRepository,
    PayableRepository,
    ReceivableRepository,
)
from app.modules.identity.repository import UserRepository
from app.modules.purchasing.repository import PurchaseOrderRepository
from app.modules.sales.repository import InvoiceRepository

logger = get_logger(__name__)


class FinanceService:
    """Finance service handling double-entry bookkeeping and accounting logic."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize finance service."""
        self._session = session
        self._account_repo = AccountRepository(session)
        self._period_repo = FinancialPeriodRepository(session)
        self._journal_repo = JournalEntryRepository(session)
        self._balance_repo = AccountBalanceRepository(session)
        self._receivable_repo = ReceivableRepository(session)
        self._payable_repo = PayableRepository(session)
        self._customer_repo = CustomerRepository(session)
        self._supplier_repo = SupplierRepository(session)
        self._user_repo = UserRepository(session)
        self._invoice_repo = InvoiceRepository(session)
        self._purchase_order_repo = PurchaseOrderRepository(session)

    # ===== Number Generation =====

    def _generate_entry_number(self) -> str:
        """Generate a unique journal entry number."""
        return f"JE-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    def _generate_payment_number(self) -> str:
        """Generate a unique payment number."""
        return f"PMT-{utc_now().strftime('%Y%m%d')}-{uuid4().hex[:8].upper()}"

    # ===== Account Operations =====

    async def create_account(
        self,
        organization_id: UUID,
        code: str,
        name: str,
        account_type: AccountType,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Account:
        """Create a new account."""
        if kwargs.get("parent_id"):
            await self._account_repo.get_by_id_or_raise(kwargs["parent_id"], organization_id)

        # Domain Invariant: Code uniqueness per organization
        existing = await self._account_repo.get_by_code(organization_id, code)
        if existing:
            raise ConflictError(f"Account with code '{code}' already exists")

        account = await self._account_repo.create(
            organization_id=organization_id,
            code=code,
            name=name,
            account_type=account_type,
            **kwargs,
        )

        logger.info(
            "account_created",
            account_id=str(account.id),
            actor_id=str(actor_id) if actor_id else None,
        )
        return account

    async def get_account(self, account_id: UUID, organization_id: UUID) -> Account:
        """Get an account by ID within an organization."""
        return await self._account_repo.get_by_id_or_raise(account_id, organization_id)

    async def update_account(self, account_id: UUID, organization_id: UUID, **kwargs: Any) -> Account:
        """Update an account within an organization."""
        account = await self._account_repo.get_by_id_or_raise(account_id, organization_id)
        return await self._account_repo.update(account, **kwargs)

    async def delete_account(self, account_id: UUID, organization_id: UUID) -> None:
        """Delete an account within an organization if it has no protected activity."""
        account = await self._account_repo.get_by_id_or_raise(account_id, organization_id)
        if account.is_system:
            raise ValidationError("Cannot delete system accounts")
        if account.children:
            raise ValidationError("Cannot delete account with child accounts")
        await self._account_repo.delete(account)

    async def get_accounts(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Account], int]:
        """Get accounts with filters."""
        return await self._account_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            **filters,
        )

    async def get_account_tree(self, organization_id: UUID) -> list[Account]:
        """Get the account tree."""
        return await self._account_repo.get_tree(organization_id)

    # ===== Financial Period Operations =====

    async def create_period(
        self,
        organization_id: UUID,
        name: str,
        start_date: datetime,
        end_date: datetime,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> FinancialPeriod:
        """Create a new financial period."""
        if await self._period_repo.has_overlap(organization_id, start_date, end_date):
            raise ConflictError("Period overlaps with an existing period")

        period = await self._period_repo.create(
            organization_id=organization_id,
            name=name,
            start_date=start_date,
            end_date=end_date,
            **kwargs,
        )

        # Domain Rule: Initialize balances for existing accounts
        account_ids = await self._account_repo.get_ids_by_organization(organization_id)
        for account_id in account_ids:
            await self._balance_repo.create(
                account_id=account_id,
                period_id=period.id,
                opening_balance=Decimal(0),
            )

        logger.info(
            "financial_period_created",
            period_id=str(period.id),
            actor_id=str(actor_id) if actor_id else None,
        )
        return period

    async def get_period(self, period_id: UUID, organization_id: UUID) -> FinancialPeriod:
        """Get a period by ID within an organization."""
        return await self._period_repo.get_by_id_or_raise(period_id, organization_id)

    async def get_current_period(self, organization_id: UUID) -> Optional[FinancialPeriod]:
        """Get the current open period."""
        return await self._period_repo.get_current(organization_id)

    async def get_periods(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[FinancialPeriodStatus] = None,
    ) -> Tuple[list[FinancialPeriod], int]:
        """Get financial periods for an organization."""
        return await self._period_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
        )

    async def close_period(
        self,
        period_id: UUID,
        organization_id: UUID,
        closed_by: UUID,
    ) -> FinancialPeriod:
        """Close an open financial period after all draft entries are handled."""
        period = await self._period_repo.get_by_id_or_raise(period_id, organization_id)
        if period.is_closed:
            raise ValidationError("Period is already closed")

        entries, _ = await self._journal_repo.get_by_period(
            period_id=period.id,
            status=JournalEntryStatus.DRAFT,
            limit=1,
        )
        if entries:
            raise ValidationError("Cannot close period with draft journal entries")

        period.close(closed_by)
        await self._session.flush()
        return period

    # ===== Journal Entry Operations =====

    async def create_journal_entry(
        self,
        organization_id: UUID,
        period_id: UUID,
        description: str,
        lines: list[dict[str, Any]],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> JournalEntry:
        """Create a journal entry."""
        # Validate period
        period = await self._period_repo.get_by_id_or_raise(period_id, organization_id)

        if period.status != FinancialPeriodStatus.OPEN:
            raise ValidationError("Cannot create entries in a closed or locked period")

        # Validate accounts belong to organization
        for line in lines:
            account = await self._account_repo.get_by_id(line["account_id"], organization_id)
            if account is None:
                raise ResourceNotFoundError("Account", str(line["account_id"]))
            if not account.is_active:
                raise ValidationError("Cannot post to inactive accounts")

        entry_number = self._generate_entry_number()

        entry = await self._journal_repo.create(
            organization_id=organization_id,
            period_id=period_id,
            entry_number=entry_number,
            description=description,
            created_by=actor_id,
            entry_date=kwargs.get("entry_date") or utc_now(),
            reference_type=kwargs.get("reference_type"),
            reference_id=kwargs.get("reference_id"),
            extra_metadata=kwargs.get("extra_metadata"),
        )

        entry_lines = []
        for line_data in lines:
            entry_lines.append(JournalEntryLine.create(
                entry_id=entry.id,
                account_id=line_data["account_id"],
                debit=line_data.get("debit", Decimal(0)),
                credit=line_data.get("credit", Decimal(0)),
                description=line_data.get("description"),
                extra_metadata=line_data.get("extra_metadata"),
            ))
        entry.lines.extend(entry_lines)

        # Domain Invariant: Entry must be balanced
        if not entry.is_balanced():
            raise ValidationError("Journal entry is not balanced")

        await self._session.flush()

        logger.info(
            "journal_entry_created",
            entry_id=str(entry.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return entry

    async def post_journal_entry(
        self,
        organization_id: UUID,
        entry_id: UUID,
        posted_by: UUID,
    ) -> JournalEntry:
        """Post a journal entry."""
        entry = await self._journal_repo.get_by_id_or_raise(entry_id, organization_id)

        if entry.status != JournalEntryStatus.DRAFT:
            raise ValidationError(f"Cannot post entry with status {entry.status}")

        period = await self._period_repo.get_by_id(entry.period_id, organization_id)
        if period and period.status != FinancialPeriodStatus.OPEN:
            raise ValidationError("Cannot post to a closed period")
        if not entry.is_balanced():
            raise ValidationError("Journal entry is not balanced")

        entry.post(posted_by)
        await self._session.flush()

        await self._update_account_balances(entry)

        logger.info(
            "journal_entry_posted",
            entry_id=str(entry.id),
            posted_by=str(posted_by),
        )

        return entry

    async def _update_account_balances(self, entry: JournalEntry) -> None:
        """Update account balances for a posted entry."""
        for line in entry.lines:
            balance = await self._balance_repo.get_by_account_period(
                line.account_id,
                entry.period_id,
            )
            if not balance:
                opening_balance = await self._get_account_opening_balance(
                    line.account_id,
                    entry.organization_id,
                    entry.period_id,
                )
                balance = await self._balance_repo.create(
                    account_id=line.account_id,
                    period_id=entry.period_id,
                    opening_balance=opening_balance,
                )

            account = line.account or await self._account_repo.get_by_id(
                line.account_id,
                entry.organization_id,
            )
            if account is None:
                raise ResourceNotFoundError("Account", str(line.account_id))

            total_debits = balance.total_debits + line.debit
            total_credits = balance.total_credits + line.credit
            balance.total_debits = total_debits
            balance.total_credits = total_credits
            if account.is_debit_account():
                net_change = total_debits - total_credits
            else:
                net_change = total_credits - total_debits
            balance.closing_balance = balance.opening_balance + net_change

        await self._session.flush()

    async def _get_account_opening_balance(
        self,
        account_id: UUID,
        organization_id: UUID,
        period_id: UUID,
    ) -> Decimal:
        """Get opening balance from previous period."""
        period = await self._period_repo.get_by_id(period_id, organization_id)
        if not period:
            return Decimal(0)

        periods, _ = await self._period_repo.get_by_organization(period.organization_id)
        previous_periods = [p for p in periods if p.end_date < period.start_date]
        if not previous_periods:
            return Decimal(0)

        previous_period = max(previous_periods, key=lambda p: p.end_date)
        balance = await self._balance_repo.get_by_account_period(
            account_id,
            previous_period.id,
        )

        if balance:
            return balance.closing_balance

        for p in sorted(previous_periods, key=lambda x: x.end_date, reverse=True):
            balance = await self._balance_repo.get_by_account_period(
                account_id,
                p.id,
            )
            if balance:
                return balance.closing_balance

        return Decimal(0)

    async def get_journal_entries(
        self,
        organization_id: UUID,
        period_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[JournalEntryStatus] = None,
    ) -> Tuple[list[JournalEntry], int]:
        """Get journal entries for a tenant-owned period."""
        await self._period_repo.get_by_id_or_raise(period_id, organization_id)
        return await self._journal_repo.get_by_period(
            period_id=period_id,
            limit=limit,
            offset=offset,
            status=status,
        )

    async def get_journal_entry(self, entry_id: UUID, organization_id: UUID) -> JournalEntry:
        """Get a journal entry by ID within an organization."""
        return await self._journal_repo.get_by_id_or_raise(entry_id, organization_id)

    async def cancel_journal_entry(self, entry_id: UUID, organization_id: UUID) -> JournalEntry:
        """Cancel a draft journal entry within an organization."""
        entry = await self._journal_repo.get_by_id_or_raise(entry_id, organization_id)
        if entry.status == JournalEntryStatus.POSTED:
            raise ValidationError("Cannot cancel a posted entry. Create a reversing entry instead.")
        entry.cancel()
        await self._session.flush()
        return entry

    # ===== Receivable Operations =====

    async def create_receivable(
        self,
        organization_id: UUID,
        customer_id: UUID,
        reference_number: str,
        amount: Decimal,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Receivable:
        """Create a receivable."""
        await self._customer_repo.get_by_id_or_raise(customer_id, organization_id)

        invoice_id = kwargs.get("invoice_id")
        if invoice_id is not None:
            invoice = await self._invoice_repo.get_by_id(invoice_id)
            if invoice is None:
                raise ResourceNotFoundError("Invoice", str(invoice_id))
            if invoice.organization_id != organization_id or invoice.customer_id != customer_id:
                raise ValidationError("Invoice does not belong to this customer and organization")

        receivable = await self._receivable_repo.create(
            organization_id=organization_id,
            customer_id=customer_id,
            reference_number=reference_number,
            amount=amount,
            **kwargs,
        )

        logger.info(
            "receivable_created",
            receivable_id=str(receivable.id),
            customer_id=str(customer_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return receivable

    async def get_receivables(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PaymentStatus] = None,
        customer_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[Receivable], int]:
        """Get tenant receivables with filters."""
        return await self._receivable_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            customer_id=customer_id,
            start_date=start_date,
            end_date=end_date,
        )

    async def get_overdue_receivables(self, organization_id: UUID) -> list[Receivable]:
        """Get overdue receivables within an organization."""
        return await self._receivable_repo.get_overdue(organization_id)

    async def get_receivable(self, receivable_id: UUID, organization_id: UUID) -> Receivable:
        """Get a receivable within an organization."""
        return await self._receivable_repo.get_by_id_or_raise(receivable_id, organization_id)

    async def record_receivable_payment(
        self,
        organization_id: UUID,
        receivable_id: UUID,
        amount: Decimal,
        payment_method: PaymentMethod = PaymentMethod.BANK_TRANSFER,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> ReceivablePayment:
        """Record a payment against a receivable."""
        receivable = await self._receivable_repo.get_by_id_or_raise(receivable_id, organization_id)

        if receivable.status == PaymentStatus.PAID:
            raise ConflictError("Receivable is already paid")

        if receivable.status == PaymentStatus.CANCELLED:
            raise ValidationError("Cannot pay a cancelled receivable")

        if amount > receivable.balance:
            raise ValidationError(f"Amount {amount} exceeds balance {receivable.balance}")

        payment_number = self._generate_payment_number()

        payment = ReceivablePayment.create(
            receivable_id=receivable.id,
            organization_id=receivable.organization_id,
            payment_number=payment_number,
            amount=amount,
            created_by=actor_id,
            payment_date=kwargs.get("payment_date") or utc_now(),
            payment_method=payment_method,
            reference_number=kwargs.get("reference_number"),
            notes=kwargs.get("notes"),
            extra_metadata=kwargs.get("extra_metadata"),
        )
        self._session.add(payment)

        await self._receivable_repo.record_payment(receivable, amount)

        await self._create_receivable_payment_journal_entry(
            receivable,
            payment,
            actor_id,
        )

        logger.info(
            "receivable_payment_recorded",
            receivable_id=str(receivable.id),
            payment_id=str(payment.id),
            actor_id=str(actor_id) if actor_id else None,
            amount=float(amount),
        )

        return payment

    async def _create_receivable_payment_journal_entry(
        self,
        receivable: Receivable,
        payment: ReceivablePayment,
        actor_id: Optional[UUID],
    ) -> None:
        """Create a journal entry for a receivable payment."""
        period = await self._period_repo.get_current(receivable.organization_id)
        if not period:
            raise ValidationError("No open financial period found")

        cash_account = await self._account_repo.get_by_code(
            receivable.organization_id,
            "1000",
        )
        if not cash_account:
            raise ValidationError("Cash account not found")

        receivable_account = await self._account_repo.get_by_code(
            receivable.organization_id,
            "1200",
        )
        if not receivable_account:
            raise ValidationError("Receivable account not found")

        entry = await self._journal_repo.create(
            organization_id=receivable.organization_id,
            period_id=period.id,
            entry_number=self._generate_entry_number(),
            description=f"Payment from {receivable.customer_id} for {receivable.reference_number}",
            created_by=actor_id,
            reference_type="receivable_payment",
            reference_id=payment.id,
        )

        line1 = JournalEntryLine.create(
            entry_id=entry.id,
            account_id=cash_account.id,
            debit=payment.amount,
            credit=Decimal(0),
        )
        self._session.add(line1)

        line2 = JournalEntryLine.create(
            entry_id=entry.id,
            account_id=receivable_account.id,
            debit=Decimal(0),
            credit=payment.amount,
        )
        self._session.add(line2)

        await self._session.flush()

        if actor_id:
            await self.post_journal_entry(receivable.organization_id, entry.id, posted_by=actor_id)

    # ===== Payable Operations =====

    async def create_payable(
        self,
        organization_id: UUID,
        supplier_id: UUID,
        reference_number: str,
        amount: Decimal,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Payable:
        """Create a payable."""
        await self._supplier_repo.get_by_id_or_raise(supplier_id, organization_id)

        purchase_order_id = kwargs.get("purchase_order_id")
        if purchase_order_id is not None:
            purchase_order = await self._purchase_order_repo.get_by_id(purchase_order_id)
            if purchase_order is None:
                raise ResourceNotFoundError("PurchaseOrder", str(purchase_order_id))
            if purchase_order.organization_id != organization_id or purchase_order.supplier_id != supplier_id:
                raise ValidationError("Purchase order does not belong to this supplier and organization")

        payable = await self._payable_repo.create(
            organization_id=organization_id,
            supplier_id=supplier_id,
            reference_number=reference_number,
            amount=amount,
            **kwargs,
        )

        logger.info(
            "payable_created",
            payable_id=str(payable.id),
            supplier_id=str(supplier_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return payable

    async def get_payables(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        status: Optional[PaymentStatus] = None,
        supplier_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Tuple[list[Payable], int]:
        """Get tenant payables with filters."""
        return await self._payable_repo.get_by_organization(
            organization_id=organization_id,
            limit=limit,
            offset=offset,
            status=status,
            supplier_id=supplier_id,
            start_date=start_date,
            end_date=end_date,
        )

    async def get_overdue_payables(self, organization_id: UUID) -> list[Payable]:
        """Get overdue payables within an organization."""
        return await self._payable_repo.get_overdue(organization_id)

    async def get_payable(self, payable_id: UUID, organization_id: UUID) -> Payable:
        """Get a payable within an organization."""
        return await self._payable_repo.get_by_id_or_raise(payable_id, organization_id)

    async def record_payable_payment(
        self,
        organization_id: UUID,
        payable_id: UUID,
        amount: Decimal,
        payment_method: PaymentMethod = PaymentMethod.BANK_TRANSFER,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> PayablePayment:
        """Record a payment against a payable."""
        payable = await self._payable_repo.get_by_id_or_raise(payable_id, organization_id)

        if payable.status == PaymentStatus.PAID:
            raise ConflictError("Payable is already paid")

        if payable.status == PaymentStatus.CANCELLED:
            raise ValidationError("Cannot pay a cancelled payable")

        if amount > payable.balance:
            raise ValidationError(f"Amount {amount} exceeds balance {payable.balance}")

        payment_number = self._generate_payment_number()

        payment = PayablePayment.create(
            payable_id=payable.id,
            organization_id=payable.organization_id,
            payment_number=payment_number,
            amount=amount,
            created_by=actor_id,
            payment_date=kwargs.get("payment_date") or utc_now(),
            payment_method=payment_method,
            reference_number=kwargs.get("reference_number"),
            notes=kwargs.get("notes"),
            extra_metadata=kwargs.get("extra_metadata"),
        )
        self._session.add(payment)

        await self._payable_repo.record_payment(payable, amount)

        await self._create_payable_payment_journal_entry(
            payable,
            payment,
            actor_id,
        )

        logger.info(
            "payable_payment_recorded",
            payable_id=str(payable.id),
            payment_id=str(payment.id),
            actor_id=str(actor_id) if actor_id else None,
            amount=float(amount),
        )

        return payment

    async def _create_payable_payment_journal_entry(
        self,
        payable: Payable,
        payment: PayablePayment,
        actor_id: Optional[UUID],
    ) -> None:
        """Create a journal entry for a payable payment."""
        period = await self._period_repo.get_current(payable.organization_id)
        if not period:
            raise ValidationError("No open financial period found")

        cash_account = await self._account_repo.get_by_code(
            payable.organization_id,
            "1000",
        )
        if not cash_account:
            raise ValidationError("Cash account not found")

        payable_account = await self._account_repo.get_by_code(
            payable.organization_id,
            "2000",
        )
        if not payable_account:
            raise ValidationError("Payable account not found")

        entry = await self._journal_repo.create(
            organization_id=payable.organization_id,
            period_id=period.id,
            entry_number=self._generate_entry_number(),
            description=f"Payment to {payable.supplier_id} for {payable.reference_number}",
            created_by=actor_id,
            reference_type="payable_payment",
            reference_id=payment.id,
        )

        line1 = JournalEntryLine.create(
            entry_id=entry.id,
            account_id=payable_account.id,
            debit=payment.amount,
            credit=Decimal(0),
        )
        self._session.add(line1)

        line2 = JournalEntryLine.create(
            entry_id=entry.id,
            account_id=cash_account.id,
            debit=Decimal(0),
            credit=payment.amount,
        )
        self._session.add(line2)

        await self._session.flush()

        if actor_id:
            await self.post_journal_entry(payable.organization_id, entry.id, posted_by=actor_id)

    # ===== Trial Balance =====

    async def get_trial_balance(
        self,
        organization_id: UUID,
        period_id: UUID,
    ) -> dict[str, Any]:
        """Get the trial balance for a period."""
        period = await self._period_repo.get_by_id_or_raise(period_id, organization_id)
        balances, _ = await self._balance_repo.get_by_period(period_id)

        items = []
        total_debits = Decimal(0)
        total_credits = Decimal(0)

        for balance in balances:
            account = await self._account_repo.get_by_id(balance.account_id, organization_id)
            if not account:
                continue

            if account.normal_balance == "debit":
                debit_balance = balance.closing_balance
                credit_balance = Decimal(0)
            else:
                debit_balance = Decimal(0)
                credit_balance = balance.closing_balance

            total_debits += debit_balance
            total_credits += credit_balance

            items.append({
                "account_id": account.id,
                "account_code": account.code,
                "account_name": account.name,
                "account_type": account.account_type,
                "debit_balance": debit_balance,
                "credit_balance": credit_balance,
                "net_balance": balance.closing_balance,
            })

        return {
            "period_id": period.id,
            "period_name": period.name,
            "total_debits": total_debits,
            "total_credits": total_credits,
            "items": items,
        }
