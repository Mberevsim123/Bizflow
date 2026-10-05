import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"
import type { PaymentInitializationResult, PaymentMethod as ExternalPaymentMethod, PaymentProviderCode, PaymentTransaction, PaymentVerificationResult } from "@/features/payments/types"

export type SubscriptionStatus = "active" | "trialing" | "past_due" | "cancelled" | "unpaid" | "paused" | "expired" | "pending"
export type BillingPeriod = "monthly" | "quarterly" | "annual" | "custom"
export type InvoiceStatus = "draft" | "sent" | "paid" | "partially_paid" | "overdue" | "cancelled" | "refunded"
export type PaymentStatus = "pending" | "completed" | "failed" | "refunded" | "cancelled"
export type PaymentMethod = "credit_card" | "debit_card" | "bank_transfer" | "paypal" | "stripe" | "crypto" | "other"
export type UsageUnit = "requests" | "api_calls" | "storage_mb" | "users" | "transactions" | "minutes" | "hours" | "gb" | "items" | "custom"

export interface SubscriptionPlan {
  id: string
  organization_id: string
  name: string
  slug: string
  description: string | null
  price: string | number
  billing_period: BillingPeriod
  trial_days: number
  is_active: boolean
  is_default: boolean
  features: Record<string, unknown>[]
  limits: Record<string, unknown>
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  subscription_count?: number | null
}

export interface Subscription {
  id: string
  organization_id: string
  plan_id: string
  customer_id: string
  status: SubscriptionStatus
  start_date: string
  end_date: string | null
  trial_end_date: string | null
  cancelled_at: string | null
  auto_renew: boolean
  billing_day: number
  currency: string
  discount: number
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  plan_name?: string | null
  plan_price?: string | number | null
  customer_name?: string | null
}

export interface SubscriptionUsage {
  id: string
  subscription_id: string
  metric: string
  value: number
  unit: UsageUnit
  period_start: string
  period_end: string
  limit: number | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  percentage_used?: number | null
  is_exceeded?: boolean | null
}

export interface BillingInvoiceItem {
  id: string
  invoice_id: string
  description: string
  quantity: number
  unit_price: string | number
  subtotal: string | number
  tax: string | number
  discount: string | number
  total: string | number
  metadata?: Record<string, unknown> | null
  created_at: string
}

export interface BillingInvoice {
  id: string
  organization_id: string
  subscription_id: string | null
  customer_id: string
  invoice_number: string
  status: InvoiceStatus
  invoice_date: string
  due_date: string | null
  subtotal: string | number
  tax: string | number
  discount: string | number
  total: string | number
  paid_amount: string | number
  balance_due: string | number
  currency: string
  notes: string | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  items: BillingInvoiceItem[]
  customer_name?: string | null
  is_overdue?: boolean | null
}

export interface Payment {
  id: string
  organization_id: string
  subscription_id: string | null
  invoice_id: string | null
  customer_id: string
  payment_number: string
  amount: string | number
  method: PaymentMethod
  status: PaymentStatus
  transaction_id: string | null
  payment_date: string
  notes: string | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  invoice_number?: string | null
  customer_name?: string | null
}

export interface BillingInvoiceDetail extends BillingInvoice {
  payments: Payment[]
}

export interface SubscriptionDetail extends Subscription {
  usage: SubscriptionUsage[]
  invoices: BillingInvoice[]
  is_active: boolean | null
  days_remaining: number | null
  days_in_trial: number | null
}

export interface BillingSummary {
  total_subscriptions: number
  active_subscriptions: number
  trial_subscriptions: number
  cancelled_subscriptions: number
  total_revenue: string | number
  monthly_recurring_revenue: string | number
  annual_recurring_revenue: string | number
  by_plan: { name: string; count: number; revenue: string | number }[]
  by_status: { status: SubscriptionStatus; count: number }[]
}

export interface UsageLimit {
  metric: string
  current_usage: number
  limit: number | null
  percentage_used: number
  is_exceeded: boolean
  unit: string
  period_start: string
  period_end: string
}

export type PlanPage = PaginatedResponse<SubscriptionPlan>
export type SubscriptionPage = PaginatedResponse<Subscription>
export type InvoicePage = PaginatedResponse<BillingInvoice>
export type PaymentPage = PaginatedResponse<Payment>
export type UsagePage = PaginatedResponse<SubscriptionUsage>

export interface PlanFilters extends PaginationParams {
  include_inactive?: boolean
}

export interface SubscriptionFilters extends PaginationParams {
  status?: SubscriptionStatus | "all"
  customer_id?: string
  plan_id?: string
}

export interface InvoiceFilters extends PaginationParams {
  status?: InvoiceStatus | "all"
  customer_id?: string
  subscription_id?: string
  start_date?: string
  end_date?: string
}

export interface PaymentFilters extends PaginationParams {
  status?: PaymentStatus | "all"
  customer_id?: string
  start_date?: string
  end_date?: string
}

export interface CreatePlanRequest {
  name: string
  slug?: string
  description?: string
  price: number
  billing_period: BillingPeriod
  trial_days?: number
  is_active?: boolean
  is_default?: boolean
  features?: Record<string, unknown>[]
  limits?: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export type UpdatePlanRequest = Partial<Omit<CreatePlanRequest, "slug">>

export interface CreateSubscriptionRequest {
  plan_id: string
  customer_id: string
  start_date?: string
  trial_end_date?: string
  auto_renew?: boolean
  billing_day?: number
  currency?: string
  discount?: number
  metadata?: Record<string, unknown>
}

export interface UpdateSubscriptionRequest {
  plan_id?: string
  auto_renew?: boolean
  billing_day?: number
  discount?: number
  metadata?: Record<string, unknown>
}

export interface CreateInvoiceItemRequest {
  description: string
  quantity: number
  unit_price: number
  tax?: number
  discount?: number
  metadata?: Record<string, unknown>
}

export interface CreateInvoiceRequest {
  customer_id: string
  subscription_id?: string
  due_date?: string
  currency?: string
  notes?: string
  items: CreateInvoiceItemRequest[]
  metadata?: Record<string, unknown>
}

export interface PaymentRequest {
  invoice_id: string
  amount: number
  method: PaymentMethod
  transaction_id?: string
  payment_date?: string
  notes?: string
  metadata?: Record<string, unknown>
}

export interface ExternalInvoicePaymentInitializeRequest {
  payment_method: ExternalPaymentMethod
  provider?: PaymentProviderCode | null
  callback_url?: string | null
}

export interface ExternalInvoicePaymentInitializeResponse {
  invoice: BillingInvoice
  payment: PaymentTransaction
  initialization: PaymentInitializationResult
}

export interface ExternalInvoicePaymentVerificationResponse {
  invoice: BillingInvoice
  payment: PaymentTransaction
  verification: PaymentVerificationResult
}
