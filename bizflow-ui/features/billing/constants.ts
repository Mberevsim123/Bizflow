import type { Route } from "next"
import type { BillingPeriod, InvoiceStatus, PaymentMethod, PaymentStatus, SubscriptionStatus } from "./types"

const billingRoute = (path: string) => path as Route

export const BILLING_ROUTES = {
  DASHBOARD: billingRoute("/billing"),
  PLANS: billingRoute("/billing/plans"),
  SUBSCRIPTIONS: billingRoute("/billing/subscriptions"),
  INVOICES: billingRoute("/billing/invoices"),
} as const

export const BILLING_PERMISSIONS = {
  PLAN_CREATE: "billing.plan.create",
  PLAN_READ: "billing.plan.read",
  PLAN_UPDATE: "billing.plan.update",
  PLAN_DELETE: "billing.plan.delete",
  SUBSCRIPTION_CREATE: "billing.subscription.create",
  SUBSCRIPTION_READ: "billing.subscription.read",
  SUBSCRIPTION_UPDATE: "billing.subscription.update",
  SUBSCRIPTION_CANCEL: "billing.subscription.cancel",
  SUBSCRIPTION_PAUSE: "billing.subscription.pause",
  SUBSCRIPTION_RESUME: "billing.subscription.resume",
  USAGE_READ: "billing.usage.read",
  USAGE_TRACK: "billing.usage.track",
  INVOICE_CREATE: "billing.invoice.create",
  INVOICE_READ: "billing.invoice.read",
  INVOICE_SEND: "billing.invoice.send",
  PAYMENT_CREATE: "billing.payment.create",
  PAYMENT_READ: "billing.payment.read",
  PAYMENT_REFUND: "billing.payment.refund",
  SUMMARY_READ: "billing.summary.read",
} as const

export const BILLING_PERIODS: { value: BillingPeriod; label: string }[] = [
  { value: "monthly", label: "Monthly" },
  { value: "quarterly", label: "Quarterly" },
  { value: "annual", label: "Annual" },
  { value: "custom", label: "Custom" },
]

export const SUBSCRIPTION_STATUSES: { value: SubscriptionStatus; label: string }[] = [
  { value: "active", label: "Active" },
  { value: "trialing", label: "Trialing" },
  { value: "past_due", label: "Past Due" },
  { value: "cancelled", label: "Cancelled" },
  { value: "unpaid", label: "Unpaid" },
  { value: "paused", label: "Paused" },
  { value: "expired", label: "Expired" },
  { value: "pending", label: "Pending" },
]

export const INVOICE_STATUSES: { value: InvoiceStatus; label: string }[] = [
  { value: "draft", label: "Draft" },
  { value: "sent", label: "Sent" },
  { value: "paid", label: "Paid" },
  { value: "partially_paid", label: "Partially Paid" },
  { value: "overdue", label: "Overdue" },
  { value: "cancelled", label: "Cancelled" },
  { value: "refunded", label: "Refunded" },
]

export const PAYMENT_STATUSES: { value: PaymentStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
  { value: "refunded", label: "Refunded" },
  { value: "cancelled", label: "Cancelled" },
]

export const PAYMENT_METHODS: { value: PaymentMethod; label: string }[] = [
  { value: "credit_card", label: "Credit Card" },
  { value: "debit_card", label: "Debit Card" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "paypal", label: "PayPal" },
  { value: "stripe", label: "Stripe" },
  { value: "crypto", label: "Crypto" },
  { value: "other", label: "Other" },
]

export const billingKeys = {
  all: ["billing"] as const,
  tenant: (organizationId: string | null | undefined) => [...billingKeys.all, organizationId || "no-org"] as const,
  summary: (organizationId: string | null | undefined) => [...billingKeys.tenant(organizationId), "summary"] as const,
  plans: (organizationId: string | null | undefined, filters?: object) => [...billingKeys.tenant(organizationId), "plans", filters || {}] as const,
  plan: (organizationId: string | null | undefined, id: string) => [...billingKeys.tenant(organizationId), "plan", id] as const,
  subscriptions: (organizationId: string | null | undefined, filters?: object) => [...billingKeys.tenant(organizationId), "subscriptions", filters || {}] as const,
  subscription: (organizationId: string | null | undefined, id: string) => [...billingKeys.tenant(organizationId), "subscription", id] as const,
  usage: (organizationId: string | null | undefined, id: string) => [...billingKeys.tenant(organizationId), "usage", id] as const,
  invoices: (organizationId: string | null | undefined, filters?: object) => [...billingKeys.tenant(organizationId), "invoices", filters || {}] as const,
  invoice: (organizationId: string | null | undefined, id: string) => [...billingKeys.tenant(organizationId), "invoice", id] as const,
  payments: (organizationId: string | null | undefined, filters?: object) => [...billingKeys.tenant(organizationId), "payments", filters || {}] as const,
}

export const STATUS_TONES: Record<string, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  active: "success",
  trialing: "info",
  paid: "success",
  completed: "success",
  sent: "info",
  partially_paid: "warning",
  pending: "warning",
  past_due: "destructive",
  overdue: "destructive",
  unpaid: "destructive",
  failed: "destructive",
  cancelled: "outline",
  paused: "secondary",
  expired: "outline",
  refunded: "secondary",
  draft: "outline",
}
