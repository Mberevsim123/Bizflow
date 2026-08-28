"""Finance module — chart of accounts, journal entries, general ledger.

This module provides comprehensive financial management including:
- Chart of accounts with hierarchical structure
- Journal entries and general ledger
- Accounts receivable management
- Accounts payable management
- Financial reporting and summaries
- Double-entry bookkeeping
"""

from app.modules.finance.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    AccountBalance,
    Receivable,
    ReceivablePayment,
    Payable,
    PayablePayment,
    FinancialPeriod,
    AccountType,
    JournalEntryStatus,
    PaymentStatus,
)
from app.modules.finance.routes import router
from app.modules.finance.service import FinanceService
from app.modules.finance.repository import (
    AccountRepository,
    JournalEntryRepository,
    AccountBalanceRepository,
    ReceivableRepository,
    PayableRepository,
    FinancialPeriodRepository,
)
from app.modules.finance.schemas import (
    AccountCreateRequest,
    AccountUpdateRequest,
    AccountResponse,
    AccountDetailResponse,
    JournalEntryCreateRequest,
    JournalEntryResponse,
    JournalEntryDetailResponse,
    ReceivableCreateRequest,
    ReceivableResponse,
    ReceivablePaymentRequest,
    PayableCreateRequest,
    PayableResponse,
    PayablePaymentRequest,
    FinancialPeriodCreateRequest,
    FinancialPeriodResponse,
    TrialBalanceResponse,
    AccountBalanceResponse,
)

__all__ = [
    # Models
    "Account",
    "JournalEntry",
    "JournalEntryLine",
    "AccountBalance",
    "Receivable",
    "ReceivablePayment",
    "Payable",
    "PayablePayment",
    "FinancialPeriod",
    "AccountType",
    "JournalEntryStatus",
    "PaymentStatus",
    # Routes
    "router",
    # Services
    "FinanceService",
    # Repositories
    "AccountRepository",
    "JournalEntryRepository",
    "AccountBalanceRepository",
    "ReceivableRepository",
    "PayableRepository",
    "FinancialPeriodRepository",
    # Schemas
    "AccountCreateRequest",
    "AccountUpdateRequest",
    "AccountResponse",
    "AccountDetailResponse",
    "JournalEntryCreateRequest",
    "JournalEntryResponse",
    "JournalEntryDetailResponse",
    "ReceivableCreateRequest",
    "ReceivableResponse",
    "ReceivablePaymentRequest",
    "PayableCreateRequest",
    "PayableResponse",
    "PayablePaymentRequest",
    "FinancialPeriodCreateRequest",
    "FinancialPeriodResponse",
    "TrialBalanceResponse",
    "AccountBalanceResponse",
]