import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type {
  OrganizationPaymentConfig,
  OrganizationPaymentConfigRefreshRequest,
  OrganizationPaymentConfigUpsertRequest,
  OrganizationPaymentOnboardingRequest,
  PaymentReconciliationRunPage,
  PaymentReconciliationRunRequest,
  PaymentReconciliationRun,
  PaymentRefundPage,
  PaymentRefundRequest,
  PaymentRefund,
  PaymentInitializationResult,
  PaymentInitializeRequest,
  PaymentTransactionCreateRequest,
  PaymentTransactionDetail,
  PaymentTransactionFilters,
  PaymentTransactionPage,
  PaymentVerificationResult,
} from "./types"

const BASE_PATH = "/payments"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  )
}

export async function getPaymentTransactions(filters?: PaymentTransactionFilters): Promise<APIResponse<PaymentTransactionPage>> {
  const response = await apiClient.get(`${BASE_PATH}/transactions`, { params: compactParams(filters) })
  return response.data
}

export async function getPaymentTransaction(id: string): Promise<APIResponse<PaymentTransactionDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/transactions/${id}`)
  return response.data
}

export async function createPaymentTransaction(data: PaymentTransactionCreateRequest): Promise<APIResponse<PaymentTransactionDetail>> {
  const response = await apiClient.post(`${BASE_PATH}/transactions`, data)
  return response.data
}

export async function initializePaymentTransaction(id: string, data: PaymentInitializeRequest): Promise<APIResponse<PaymentInitializationResult>> {
  const response = await apiClient.post(`${BASE_PATH}/transactions/${id}/initialize`, data)
  return response.data
}

export async function verifyPaymentTransaction(id: string): Promise<APIResponse<PaymentVerificationResult>> {
  const response = await apiClient.post(`${BASE_PATH}/transactions/${id}/verify`)
  return response.data
}

export async function refundPaymentTransaction(id: string, data: PaymentRefundRequest): Promise<APIResponse<PaymentRefund>> {
  const response = await apiClient.post(`${BASE_PATH}/transactions/${id}/refund`, data)
  return response.data
}

export async function getPaymentRefunds(params?: object): Promise<APIResponse<PaymentRefundPage>> {
  const response = await apiClient.get(`${BASE_PATH}/refunds`, { params: compactParams(params) })
  return response.data
}

export async function runPaymentReconciliation(data: PaymentReconciliationRunRequest): Promise<APIResponse<PaymentReconciliationRun>> {
  const response = await apiClient.post(`${BASE_PATH}/reconciliation/run`, data)
  return response.data
}

export async function getPaymentReconciliationRuns(params?: object): Promise<APIResponse<PaymentReconciliationRunPage>> {
  const response = await apiClient.get(`${BASE_PATH}/reconciliation`, { params: compactParams(params) })
  return response.data
}

export async function getPaymentConfigs(): Promise<APIResponse<OrganizationPaymentConfig[]>> {
  const response = await apiClient.get(`${BASE_PATH}/configs`)
  return response.data
}

export async function upsertPaymentConfig(data: OrganizationPaymentConfigUpsertRequest): Promise<APIResponse<OrganizationPaymentConfig>> {
  const response = await apiClient.put(`${BASE_PATH}/configs`, data)
  return response.data
}

export async function onboardPaymentConfig(data: OrganizationPaymentOnboardingRequest): Promise<APIResponse<OrganizationPaymentConfig>> {
  const response = await apiClient.post(`${BASE_PATH}/configs/onboard`, data)
  return response.data
}

export async function refreshPaymentSettlement(data: OrganizationPaymentConfigRefreshRequest): Promise<APIResponse<OrganizationPaymentConfig>> {
  const response = await apiClient.post(`${BASE_PATH}/configs/settlement/refresh`, data)
  return response.data
}
