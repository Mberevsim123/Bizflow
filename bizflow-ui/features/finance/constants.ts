import type { Route } from "next"

import type {
  AccountType,
  FinancialPeriodStatus,
  JournalEntryStatus,
  PaymentMethod,
  PaymentStatus,
} from "./types"

const financeRoute = (path: string) => path as Route

export const FINANCE_ROUTES = {
  DASHBOARD: financeRoute("/finance"),
  ACCOUNTS: financeRoute("/finance/accounts"),
  JOURNAL_ENTRIES: financeRoute("/finance/journal-entries"),
  RECEIVABLES: financeRoute("/finance/receivables"),
  PAYABLES: financeRoute("/finance/payables"),
  PERIODS: financeRoute("/finance/periods"),
  TRIAL_BALANCE: financeRoute("/finance/trial-balance"),
} as const

export const FINANCE_PERMISSIONS = {
  ACCOUNT_CREATE: "finance.account.create",
  ACCOUNT_READ: "finance.account.read",
  ACCOUNT_UPDATE: "finance.account.update",
  ACCOUNT_DELETE: "finance.account.delete",
  PERIOD_CREATE: "finance.period.create",
  PERIOD_READ: "finance.period.read",
  PERIOD_CLOSE: "finance.period.close",
  JOURNAL_CREATE: "finance.journal.create",
  JOURNAL_READ: "finance.journal.read",
  JOURNAL_POST: "finance.journal.post",
  JOURNAL_CANCEL: "finance.journal.cancel",
  RECEIVABLE_CREATE: "finance.receivable.create",
  RECEIVABLE_READ: "finance.receivable.read",
  RECEIVABLE_PAY: "finance.receivable.pay",
  PAYABLE_CREATE: "finance.payable.create",
  PAYABLE_READ: "finance.payable.read",
  PAYABLE_PAY: "finance.payable.pay",
  REPORT_READ: "finance.report.read",
} as const

export const financeKeys = {
  all: ["finance"] as const,
  tenant: (organizationId: string | null | undefined) => [...financeKeys.all, organizationId || "no-org"] as const,
  accounts: (organizationId: string | null | undefined) => [...financeKeys.tenant(organizationId), "accounts"] as const,
  accountsList: (organizationId: string | null | undefined, filters?: object) =>
    [...financeKeys.accounts(organizationId), "list", filters || {}] as const,
  accountsTree: (organizationId: string | null | undefined) => [...financeKeys.accounts(organizationId), "tree"] as const,
  accountDetail: (organizationId: string | null | undefined, id: string) =>
    [...financeKeys.accounts(organizationId), "detail", id] as const,
  periods: (organizationId: string | null | undefined) => [...financeKeys.tenant(organizationId), "periods"] as const,
  periodsList: (organizationId: string | null | undefined, filters?: object) =>
    [...financeKeys.periods(organizationId), "list", filters || {}] as const,
  currentPeriod: (organizationId: string | null | undefined) => [...financeKeys.periods(organizationId), "current"] as const,
  journals: (organizationId: string | null | undefined) => [...financeKeys.tenant(organizationId), "journals"] as const,
  journalsList: (organizationId: string | null | undefined, filters?: object) =>
    [...financeKeys.journals(organizationId), "list", filters || {}] as const,
  journalDetail: (organizationId: string | null | undefined, id: string) =>
    [...financeKeys.journals(organizationId), "detail", id] as const,
  receivables: (organizationId: string | null | undefined) => [...financeKeys.tenant(organizationId), "receivables"] as const,
  receivablesList: (organizationId: string | null | undefined, filters?: object) =>
    [...financeKeys.receivables(organizationId), "list", filters || {}] as const,
  receivablesOverdue: (organizationId: string | null | undefined) =>
    [...financeKeys.receivables(organizationId), "overdue"] as const,
  payables: (organizationId: string | null | undefined) => [...financeKeys.tenant(organizationId), "payables"] as const,
  payablesList: (organizationId: string | null | undefined, filters?: object) =>
    [...financeKeys.payables(organizationId), "list", filters || {}] as const,
  payablesOverdue: (organizationId: string | null | undefined) => [...financeKeys.payables(organizationId), "overdue"] as const,
  trialBalance: (organizationId: string | null | undefined, periodId?: string) =>
    [...financeKeys.tenant(organizationId), "trial-balance", periodId || "no-period"] as const,
}

export const ACCOUNT_TYPES: { value: AccountType; label: string }[] = [
  { value: "asset", label: "Asset" },
  { value: "liability", label: "Liability" },
  { value: "equity", label: "Equity" },
  { value: "revenue", label: "Revenue" },
  { value: "expense", label: "Expense" },
  { value: "cost_of_goods_sold", label: "Cost of Goods Sold" },
  { value: "other_income", label: "Other Income" },
  { value: "other_expense", label: "Other Expense" },
]

export const PERIOD_STATUSES: { value: FinancialPeriodStatus; label: string }[] = [
  { value: "open", label: "Open" },
  { value: "closed", label: "Closed" },
  { value: "locked", label: "Locked" },
]

export const JOURNAL_STATUSES: { value: JournalEntryStatus; label: string }[] = [
  { value: "draft", label: "Draft" },
  { value: "posted", label: "Posted" },
  { value: "reversed", label: "Reversed" },
  { value: "cancelled", label: "Cancelled" },
]

export const PAYMENT_STATUSES: { value: PaymentStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "processing", label: "Processing" },
  { value: "partially_paid", label: "Partially Paid" },
  { value: "paid", label: "Paid" },
  { value: "completed", label: "Completed" },
  { value: "overdue", label: "Overdue" },
  { value: "failed", label: "Failed" },
  { value: "refunded", label: "Refunded" },
  { value: "partially_refunded", label: "Partially Refunded" },
  { value: "cancelled", label: "Cancelled" },
]

export const PAYMENT_METHODS: { value: PaymentMethod; label: string }[] = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "credit_card", label: "Credit Card" },
  { value: "debit_card", label: "Debit Card" },
  { value: "check", label: "Check" },
  { value: "online_payment", label: "Online Payment" },
  { value: "other", label: "Other" },
]

export const STATUS_TONES: Record<string, string> = {
  open: "border-emerald-200 bg-emerald-50 text-emerald-700",
  closed: "border-slate-200 bg-slate-50 text-slate-700",
  locked: "border-zinc-300 bg-zinc-100 text-zinc-800",
  draft: "border-sky-200 bg-sky-50 text-sky-700",
  posted: "border-emerald-200 bg-emerald-50 text-emerald-700",
  reversed: "border-amber-200 bg-amber-50 text-amber-700",
  cancelled: "border-zinc-200 bg-zinc-50 text-zinc-600",
  pending: "border-sky-200 bg-sky-50 text-sky-700",
  processing: "border-indigo-200 bg-indigo-50 text-indigo-700",
  partially_paid: "border-amber-200 bg-amber-50 text-amber-700",
  paid: "border-emerald-200 bg-emerald-50 text-emerald-700",
  completed: "border-emerald-200 bg-emerald-50 text-emerald-700",
  overdue: "border-rose-200 bg-rose-50 text-rose-700",
  failed: "border-rose-200 bg-rose-50 text-rose-700",
  refunded: "border-slate-200 bg-slate-50 text-slate-700",
  partially_refunded: "border-purple-200 bg-purple-50 text-purple-700",
}
