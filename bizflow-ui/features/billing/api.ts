import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type {
  BillingInvoice,
  BillingInvoiceDetail,
  BillingSummary,
  CreateInvoiceRequest,
  CreatePlanRequest,
  CreateSubscriptionRequest,
  ExternalInvoicePaymentInitializeRequest,
  ExternalInvoicePaymentInitializeResponse,
  ExternalInvoicePaymentVerificationResponse,
  InvoiceFilters,
  Payment,
  PaymentFilters,
  PaymentPage,
  PaymentRequest,
  PlanFilters,
  PlanPage,
  Subscription,
  SubscriptionDetail,
  SubscriptionFilters,
  SubscriptionPlan,
  SubscriptionUsage,
  UpdatePlanRequest,
  UpdateSubscriptionRequest,
  UsageLimit,
  UsagePage,
  InvoicePage,
  SubscriptionPage,
} from "./types"

const BASE_PATH = "/billing"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  )
}

export async function getBillingSummary(): Promise<APIResponse<BillingSummary>> {
  const response = await apiClient.get(`${BASE_PATH}/summary`)
  return response.data
}

export async function getPlans(filters?: PlanFilters): Promise<APIResponse<PlanPage>> {
  const response = await apiClient.get(`${BASE_PATH}/plans`, { params: compactParams(filters) })
  return response.data
}

export async function getPlan(id: string): Promise<APIResponse<SubscriptionPlan>> {
  const response = await apiClient.get(`${BASE_PATH}/plans/${id}`)
  return response.data
}

export async function createPlan(data: CreatePlanRequest): Promise<APIResponse<SubscriptionPlan>> {
  const response = await apiClient.post(`${BASE_PATH}/plans`, data)
  return response.data
}

export async function updatePlan(id: string, data: UpdatePlanRequest): Promise<APIResponse<SubscriptionPlan>> {
  const response = await apiClient.patch(`${BASE_PATH}/plans/${id}`, data)
  return response.data
}

export async function deletePlan(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/plans/${id}`)
}

export async function getSubscriptions(filters?: SubscriptionFilters): Promise<APIResponse<SubscriptionPage>> {
  const response = await apiClient.get(`${BASE_PATH}/subscriptions`, { params: compactParams(filters) })
  return response.data
}

export async function getSubscription(id: string): Promise<APIResponse<SubscriptionDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/subscriptions/${id}`)
  return response.data
}

export async function createSubscription(data: CreateSubscriptionRequest): Promise<APIResponse<Subscription>> {
  const response = await apiClient.post(`${BASE_PATH}/subscriptions`, data)
  return response.data
}

export async function updateSubscription(id: string, data: UpdateSubscriptionRequest): Promise<APIResponse<Subscription>> {
  const response = await apiClient.patch(`${BASE_PATH}/subscriptions/${id}`, data)
  return response.data
}

export async function cancelSubscription(id: string): Promise<APIResponse<Subscription>> {
  const response = await apiClient.post(`${BASE_PATH}/subscriptions/${id}/cancel`)
  return response.data
}

export async function pauseSubscription(id: string): Promise<APIResponse<Subscription>> {
  const response = await apiClient.post(`${BASE_PATH}/subscriptions/${id}/pause`)
  return response.data
}

export async function resumeSubscription(id: string): Promise<APIResponse<Subscription>> {
  const response = await apiClient.post(`${BASE_PATH}/subscriptions/${id}/resume`)
  return response.data
}

export async function getUsage(subscriptionId: string, params?: { page?: number; page_size?: number }): Promise<APIResponse<UsagePage>> {
  const response = await apiClient.get(`${BASE_PATH}/subscriptions/${subscriptionId}/usage`, { params: compactParams(params) })
  return response.data
}

export async function getUsageLimits(subscriptionId: string): Promise<APIResponse<UsageLimit[]>> {
  const response = await apiClient.get(`${BASE_PATH}/subscriptions/${subscriptionId}/limits`)
  return response.data
}

export async function trackUsage(subscriptionId: string, metric: string, amount: number): Promise<APIResponse<SubscriptionUsage>> {
  const response = await apiClient.post(`${BASE_PATH}/subscriptions/${subscriptionId}/usage/track`, null, { params: { metric, amount } })
  return response.data
}

export async function getInvoices(filters?: InvoiceFilters): Promise<APIResponse<InvoicePage>> {
  const response = await apiClient.get(`${BASE_PATH}/invoices`, { params: compactParams(filters) })
  return response.data
}

export async function getInvoice(id: string): Promise<APIResponse<BillingInvoiceDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/invoices/${id}`)
  return response.data
}

export async function createInvoice(data: CreateInvoiceRequest): Promise<APIResponse<BillingInvoice>> {
  const response = await apiClient.post(`${BASE_PATH}/invoices`, data)
  return response.data
}

export async function sendInvoice(id: string): Promise<APIResponse<BillingInvoice>> {
  const response = await apiClient.post(`${BASE_PATH}/invoices/${id}/send`)
  return response.data
}

export async function initializeExternalInvoicePayment(id: string, data: ExternalInvoicePaymentInitializeRequest): Promise<APIResponse<ExternalInvoicePaymentInitializeResponse>> {
  const response = await apiClient.post(`${BASE_PATH}/invoices/${id}/external-payment/initialize`, data)
  return response.data
}

export async function verifyExternalInvoicePayment(invoiceId: string, transactionId: string): Promise<APIResponse<ExternalInvoicePaymentVerificationResponse>> {
  const response = await apiClient.post(`${BASE_PATH}/invoices/${invoiceId}/external-payment/${transactionId}/verify`)
  return response.data
}

export async function recordPayment(data: PaymentRequest): Promise<APIResponse<Payment>> {
  const response = await apiClient.post(`${BASE_PATH}/payments`, data)
  return response.data
}

export async function getPayments(filters?: PaymentFilters): Promise<APIResponse<PaymentPage>> {
  const response = await apiClient.get(`${BASE_PATH}/payments`, { params: compactParams(filters) })
  return response.data
}

export async function refundPayment(id: string): Promise<APIResponse<Payment>> {
  const response = await apiClient.post(`${BASE_PATH}/payments/${id}/refund`)
  return response.data
}
