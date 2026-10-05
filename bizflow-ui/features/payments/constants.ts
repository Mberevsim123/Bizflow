import type { Route } from "next"
import type { PaymentMethod, PaymentProviderCode, PaymentPurpose, PaymentRefundStatus, PaymentStatus, ReconciliationStatus } from "./types"

const paymentRoute = (path: string) => path as Route

export const PAYMENT_ROUTES = {
  DASHBOARD: paymentRoute("/payments"),
} as const

export const PAYMENT_PERMISSIONS = {
  TRANSACTION_CREATE: "payments.transaction.create",
  TRANSACTION_READ: "payments.transaction.read",
  TRANSACTION_UPDATE: "payments.transaction.update",
  CONFIG_READ: "payments.config.read",
  CONFIG_MANAGE: "payments.config.manage",
  EVENT_READ: "payments.event.read",
  RECONCILIATION_READ: "payments.reconciliation.read",
  RECONCILIATION_RUN: "payments.reconciliation.run",
} as const

export const PAYMENT_PROVIDERS: { value: PaymentProviderCode; label: string }[] = [
  { value: "paystack", label: "Paystack" },
  { value: "flutterwave", label: "Flutterwave" },
  { value: "monnify", label: "Monnify" },
]

export const PAYMENT_METHODS: { value: PaymentMethod; label: string }[] = [
  { value: "card", label: "Card" },
  { value: "bank_transfer", label: "Bank Transfer" },
]

export const PAYMENT_PURPOSES: { value: PaymentPurpose; label: string }[] = [
  { value: "commerce_order", label: "Commerce Order" },
  { value: "bizflow_subscription", label: "BizFlow Subscription" },
]

export const PAYMENT_STATUSES: { value: PaymentStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "processing", label: "Processing" },
  { value: "success", label: "Success" },
  { value: "failed", label: "Failed" },
  { value: "cancelled", label: "Cancelled" },
  { value: "refunded", label: "Refunded" },
  { value: "partially_refunded", label: "Partially Refunded" },
  { value: "expired", label: "Expired" },
]

export const PAYMENT_STATUS_TONES: Record<PaymentStatus, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  pending: "warning",
  processing: "info",
  success: "success",
  failed: "destructive",
  cancelled: "outline",
  refunded: "secondary",
  partially_refunded: "secondary",
  expired: "outline",
}

export const PAYMENT_REFUND_STATUS_TONES: Record<PaymentRefundStatus, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  pending: "warning",
  processing: "info",
  success: "success",
  failed: "destructive",
  cancelled: "outline",
}

export const PAYMENT_RECONCILIATION_STATUS_TONES: Record<ReconciliationStatus, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  running: "info",
  success: "success",
  partial_success: "warning",
  failed: "destructive",
}

export const paymentKeys = {
  all: ["payments"] as const,
  tenant: (organizationId: string | null | undefined) => [...paymentKeys.all, organizationId || "no-org"] as const,
  transactions: (organizationId: string | null | undefined, filters?: object) => [...paymentKeys.tenant(organizationId), "transactions", filters || {}] as const,
  transaction: (organizationId: string | null | undefined, id: string) => [...paymentKeys.tenant(organizationId), "transaction", id] as const,
  refunds: (organizationId: string | null | undefined, filters?: object) => [...paymentKeys.tenant(organizationId), "refunds", filters || {}] as const,
  reconciliationRuns: (organizationId: string | null | undefined, filters?: object) => [...paymentKeys.tenant(organizationId), "reconciliation", filters || {}] as const,
  configs: (organizationId: string | null | undefined) => [...paymentKeys.tenant(organizationId), "configs"] as const,
}
