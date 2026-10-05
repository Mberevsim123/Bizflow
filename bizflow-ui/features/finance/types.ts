import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"

export type AccountType =
  | "asset"
  | "liability"
  | "equity"
  | "revenue"
  | "expense"
  | "cost_of_goods_sold"
  | "other_income"
  | "other_expense"

export type NormalBalance = "debit" | "credit"
export type FinancialPeriodStatus = "open" | "closed" | "locked"
export type JournalEntryStatus = "draft" | "posted" | "reversed" | "cancelled"
export type PaymentStatus =
  | "pending"
  | "processing"
  | "partially_paid"
  | "paid"
  | "completed"
  | "overdue"
  | "failed"
  | "refunded"
  | "partially_refunded"
  | "cancelled"
export type PaymentMethod =
  | "cash"
  | "bank_transfer"
  | "credit_card"
  | "debit_card"
  | "check"
  | "online_payment"
  | "other"

export interface Account {
  id: string
  organization_id: string
  parent_id: string | null
  code: string
  name: string
  description: string | null
  account_type: AccountType
  is_active: boolean
  is_system: boolean
  normal_balance: NormalBalance
  extra_metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  children?: Account[]
}

export interface CreateAccountRequest {
  code: string
  name: string
  description?: string | null
  account_type: AccountType
  parent_id?: string | null
  is_active?: boolean
  is_system?: boolean
  extra_metadata?: Record<string, unknown> | null
}

export interface UpdateAccountRequest {
  name?: string
  description?: string | null
  is_active?: boolean
  extra_metadata?: Record<string, unknown> | null
}

export interface AccountFilters extends PaginationParams {
  account_type?: AccountType
  is_active?: boolean
  parent_id?: string
}

export interface FinancialPeriod {
  id: string
  organization_id: string
  name: string
  start_date: string
  end_date: string
  status: FinancialPeriodStatus
  is_closed: boolean
  closed_at: string | null
  closed_by: string | null
  extra_metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface CreateFinancialPeriodRequest {
  name: string
  start_date: string
  end_date: string
  extra_metadata?: Record<string, unknown> | null
}

export interface PeriodFilters extends PaginationParams {
  status?: FinancialPeriodStatus
}

export interface JournalEntryLineRequest {
  account_id: string
  description?: string | null
  debit?: number
  credit?: number
  extra_metadata?: Record<string, unknown> | null
}

export interface JournalEntryLine extends JournalEntryLineRequest {
  id: string
  journal_entry_id: string
  account_code: string | null
  account_name: string | null
  debit: number
  credit: number
  created_at: string
  updated_at: string
}

export interface CreateJournalEntryRequest {
  period_id: string
  entry_date: string
  description: string
  reference_type?: string | null
  reference_id?: string | null
  lines: JournalEntryLineRequest[]
  extra_metadata?: Record<string, unknown> | null
}

export interface JournalEntry {
  id: string
  organization_id: string
  period_id: string
  entry_number: string
  entry_date: string
  description: string
  reference_type: string | null
  reference_id: string | null
  status: JournalEntryStatus
  created_by: string
  posted_by: string | null
  posted_at: string | null
  extra_metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  lines: JournalEntryLine[]
  period_name: string | null
  created_by_name: string | null
  posted_by_name: string | null
  total_debits: number
  total_credits: number
  is_balanced: boolean
}

export interface JournalEntryFilters extends PaginationParams {
  period_id: string
  status?: JournalEntryStatus
}

export interface CreateReceivableRequest {
  customer_id: string
  invoice_id?: string | null
  reference_number: string
  amount: number
  due_date: string
  notes?: string | null
  extra_metadata?: Record<string, unknown> | null
}

export interface Receivable {
  id: string
  organization_id: string
  customer_id: string
  invoice_id: string | null
  reference_number: string
  amount: number
  amount_paid: number
  balance: number
  due_date: string
  status: PaymentStatus
  notes: string | null
  extra_metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  customer_name: string | null
  is_overdue: boolean
}

export interface ReceivableFilters extends PaginationParams {
  status?: PaymentStatus
  customer_id?: string
  start_date?: string
  end_date?: string
}

export interface CreatePayableRequest {
  supplier_id: string
  purchase_order_id?: string | null
  reference_number: string
  amount: number
  due_date: string
  notes?: string | null
  extra_metadata?: Record<string, unknown> | null
}

export interface Payable {
  id: string
  organization_id: string
  supplier_id: string
  purchase_order_id: string | null
  reference_number: string
  amount: number
  amount_paid: number
  balance: number
  due_date: string
  status: PaymentStatus
  notes: string | null
  extra_metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
  supplier_name: string | null
  is_overdue: boolean
}

export interface PayableFilters extends PaginationParams {
  status?: PaymentStatus
  supplier_id?: string
  start_date?: string
  end_date?: string
}

export interface PaymentRequest {
  amount: number
  payment_date: string
  payment_method: PaymentMethod
  reference_number?: string | null
  notes?: string | null
  extra_metadata?: Record<string, unknown> | null
}

export interface ReceivablePaymentResult {
  payment: Record<string, unknown>
  receivable: Receivable
}

export interface PayablePaymentResult {
  payment: Record<string, unknown>
  payable: Payable
}

export interface TrialBalanceItem {
  account_id: string
  account_code: string
  account_name: string
  account_type: AccountType
  debit_balance: number
  credit_balance: number
  net_balance: number
}

export interface TrialBalance {
  period_id: string
  period_name: string
  total_debits: number
  total_credits: number
  items: TrialBalanceItem[]
}

export type AccountPage = PaginatedResponse<Account>
export type PeriodPage = PaginatedResponse<FinancialPeriod>
export type JournalEntryPage = PaginatedResponse<JournalEntry>
export type ReceivablePage = PaginatedResponse<Receivable>
export type PayablePage = PaginatedResponse<Payable>
