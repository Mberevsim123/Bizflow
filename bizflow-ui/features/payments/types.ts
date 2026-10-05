import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"

export type PaymentProviderCode = "paystack" | "flutterwave" | "monnify"
export type PaymentPurpose = "commerce_order" | "bizflow_subscription"
export type PaymentMethod = "card" | "bank_transfer"
export type PaymentStatus = "pending" | "processing" | "success" | "failed" | "cancelled" | "refunded" | "partially_refunded" | "expired"
export type PaymentRefundStatus = "pending" | "processing" | "success" | "failed" | "cancelled"
export type ReconciliationStatus = "running" | "success" | "partial_success" | "failed"
export type SettlementStatus = "pending" | "active" | "disabled" | "failed"
export type VerificationStatus = "unverified" | "pending" | "verified" | "failed"

export interface PaymentTransaction {
  id: string
  organization_id: string | null
  user_id: string | null
  order_id: string | null
  subscription_id: string | null
  billing_invoice_id: string | null
  provider: PaymentProviderCode
  provider_reference: string | null
  internal_reference: string
  payment_method: PaymentMethod
  payment_purpose: PaymentPurpose
  amount: string | number
  currency: string
  status: PaymentStatus
  metadata?: Record<string, unknown> | null
  paid_at: string | null
  created_at: string
  updated_at: string
}

export interface PaymentAttempt {
  id: string
  transaction_id: string
  provider: PaymentProviderCode
  provider_reference: string | null
  status: PaymentStatus
  failure_code: string | null
  failure_message: string | null
  attempt_number: number
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface PaymentTransactionDetail extends PaymentTransaction {
  attempts: PaymentAttempt[]
}

export interface PaymentProviderCustomerRequest {
  email?: string | null
  name?: string | null
  phone?: string | null
}

export interface PaymentInitializeRequest {
  customer?: PaymentProviderCustomerRequest
  callback_url?: string | null
}

export interface PaymentInitializationResult {
  provider: PaymentProviderCode
  provider_reference: string | null
  checkout_url: string | null
  authorization_code: string | null
  bank_name: string | null
  account_number: string | null
  account_name: string | null
  expires_at: string | null
}

export interface PaymentVerificationResult {
  provider: PaymentProviderCode
  provider_reference: string
  internal_reference: string
  status: PaymentStatus
  amount: string | number
  currency: string
  paid_at: string | null
}

export interface PaymentRefund {
  id: string
  transaction_id: string
  organization_id: string | null
  provider: PaymentProviderCode
  refund_reference: string
  provider_reference: string | null
  amount: string | number
  currency: string
  status: PaymentRefundStatus
  reason: string | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface PaymentRefundRequest {
  amount?: number | null
  reason?: string | null
}

export interface PaymentReconciliationRun {
  id: string
  organization_id: string
  provider: PaymentProviderCode | null
  status: ReconciliationStatus
  checked_count: number
  updated_count: number
  failed_count: number
  started_at: string
  completed_at: string | null
  metadata?: Record<string, unknown> | null
}

export interface PaymentReconciliationRunRequest {
  provider?: PaymentProviderCode | null
  limit?: number
}

export interface OrganizationPaymentConfig {
  id: string
  organization_id: string
  provider: PaymentProviderCode
  provider_merchant_id: string | null
  subaccount_id: string | null
  settlement_status: SettlementStatus
  verification_status: VerificationStatus
  currency: string
  enabled_payment_methods: PaymentMethod[]
  is_active: boolean
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface PaymentTransactionCreateRequest {
  provider: PaymentProviderCode
  payment_method: PaymentMethod
  payment_purpose: PaymentPurpose
  amount: number
  currency: string
  user_id?: string | null
  order_id?: string | null
  subscription_id?: string | null
  billing_invoice_id?: string | null
  metadata?: Record<string, unknown> | null
}

export interface OrganizationPaymentConfigUpsertRequest {
  provider: PaymentProviderCode
  provider_merchant_id?: string | null
  subaccount_id?: string | null
  settlement_status?: SettlementStatus
  verification_status?: VerificationStatus
  currency: string
  enabled_payment_methods: PaymentMethod[]
  is_active?: boolean
  metadata?: Record<string, unknown> | null
}

export interface OrganizationPaymentOnboardingRequest {
  provider: PaymentProviderCode
  currency: string
  business_name: string
  bank_code: string
  account_number: string
  contact_email?: string | null
  contact_name?: string | null
  contact_phone?: string | null
  country?: string
  split_type?: "percentage" | "flat" | string | null
  split_value?: number | null
  percentage_charge?: number | null
  enabled_payment_methods: PaymentMethod[]
  is_active?: boolean
  metadata?: Record<string, unknown> | null
}

export interface OrganizationPaymentConfigRefreshRequest {
  provider: PaymentProviderCode
  currency: string
}

export interface PaymentTransactionFilters extends PaginationParams {
  status?: PaymentStatus | "all"
  purpose?: PaymentPurpose | "all"
}

export type PaymentTransactionPage = PaginatedResponse<PaymentTransaction>
export type PaymentRefundPage = PaginatedResponse<PaymentRefund>
export type PaymentReconciliationRunPage = PaginatedResponse<PaymentReconciliationRun>
