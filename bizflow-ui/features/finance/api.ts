import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type {
  Account,
  AccountFilters,
  AccountPage,
  CreateAccountRequest,
  CreateFinancialPeriodRequest,
  CreateJournalEntryRequest,
  CreatePayableRequest,
  CreateReceivableRequest,
  FinancialPeriod,
  JournalEntry,
  JournalEntryFilters,
  JournalEntryPage,
  Payable,
  PayableFilters,
  PayablePage,
  PayablePaymentResult,
  PaymentRequest,
  PeriodFilters,
  PeriodPage,
  Receivable,
  ReceivableFilters,
  ReceivablePage,
  ReceivablePaymentResult,
  TrialBalance,
  UpdateAccountRequest,
} from "./types"

const BASE_PATH = "/finance"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "")
  )
}

export async function createAccount(data: CreateAccountRequest): Promise<APIResponse<Account>> {
  const response = await apiClient.post(`${BASE_PATH}/accounts`, data)
  return response.data
}

export async function getAccounts(filters?: AccountFilters): Promise<APIResponse<AccountPage>> {
  const response = await apiClient.get(`${BASE_PATH}/accounts`, { params: compactParams(filters) })
  return response.data
}

export async function getAccountTree(): Promise<APIResponse<Account[]>> {
  const response = await apiClient.get(`${BASE_PATH}/accounts/tree`)
  return response.data
}

export async function getAccount(id: string): Promise<APIResponse<Account>> {
  const response = await apiClient.get(`${BASE_PATH}/accounts/${id}`)
  return response.data
}

export async function updateAccount(id: string, data: UpdateAccountRequest): Promise<APIResponse<Account>> {
  const response = await apiClient.patch(`${BASE_PATH}/accounts/${id}`, data)
  return response.data
}

export async function deleteAccount(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/accounts/${id}`)
}

export async function createPeriod(data: CreateFinancialPeriodRequest): Promise<APIResponse<FinancialPeriod>> {
  const response = await apiClient.post(`${BASE_PATH}/periods`, data)
  return response.data
}

export async function getPeriods(filters?: PeriodFilters): Promise<APIResponse<PeriodPage>> {
  const response = await apiClient.get(`${BASE_PATH}/periods`, { params: compactParams(filters) })
  return response.data
}

export async function getCurrentPeriod(): Promise<APIResponse<FinancialPeriod | null>> {
  const response = await apiClient.get(`${BASE_PATH}/periods/current`)
  return response.data
}

export async function closePeriod(id: string): Promise<APIResponse<FinancialPeriod>> {
  const response = await apiClient.post(`${BASE_PATH}/periods/${id}/close`, {})
  return response.data
}

export async function createJournalEntry(data: CreateJournalEntryRequest): Promise<APIResponse<JournalEntry>> {
  const response = await apiClient.post(`${BASE_PATH}/journal-entries`, data)
  return response.data
}

export async function getJournalEntries(filters: JournalEntryFilters): Promise<APIResponse<JournalEntryPage>> {
  const response = await apiClient.get(`${BASE_PATH}/journal-entries`, { params: compactParams(filters) })
  return response.data
}

export async function getJournalEntry(id: string): Promise<APIResponse<JournalEntry>> {
  const response = await apiClient.get(`${BASE_PATH}/journal-entries/${id}`)
  return response.data
}

export async function postJournalEntry(id: string): Promise<APIResponse<JournalEntry>> {
  const response = await apiClient.post(`${BASE_PATH}/journal-entries/${id}/post`, {})
  return response.data
}

export async function cancelJournalEntry(id: string): Promise<APIResponse<JournalEntry>> {
  const response = await apiClient.post(`${BASE_PATH}/journal-entries/${id}/cancel`, {})
  return response.data
}

export async function createReceivable(data: CreateReceivableRequest): Promise<APIResponse<Receivable>> {
  const response = await apiClient.post(`${BASE_PATH}/receivables`, data)
  return response.data
}

export async function getReceivables(filters?: ReceivableFilters): Promise<APIResponse<ReceivablePage>> {
  const response = await apiClient.get(`${BASE_PATH}/receivables`, { params: compactParams(filters) })
  return response.data
}

export async function getOverdueReceivables(): Promise<APIResponse<Receivable[]>> {
  const response = await apiClient.get(`${BASE_PATH}/receivables/overdue`)
  return response.data
}

export async function payReceivable(id: string, data: PaymentRequest): Promise<APIResponse<ReceivablePaymentResult>> {
  const response = await apiClient.post(`${BASE_PATH}/receivables/${id}/pay`, data)
  return response.data
}

export async function createPayable(data: CreatePayableRequest): Promise<APIResponse<Payable>> {
  const response = await apiClient.post(`${BASE_PATH}/payables`, data)
  return response.data
}

export async function getPayables(filters?: PayableFilters): Promise<APIResponse<PayablePage>> {
  const response = await apiClient.get(`${BASE_PATH}/payables`, { params: compactParams(filters) })
  return response.data
}

export async function getOverduePayables(): Promise<APIResponse<Payable[]>> {
  const response = await apiClient.get(`${BASE_PATH}/payables/overdue`)
  return response.data
}

export async function payPayable(id: string, data: PaymentRequest): Promise<APIResponse<PayablePaymentResult>> {
  const response = await apiClient.post(`${BASE_PATH}/payables/${id}/pay`, data)
  return response.data
}

export async function getTrialBalance(periodId: string): Promise<APIResponse<TrialBalance>> {
  const response = await apiClient.get(`${BASE_PATH}/trial-balance`, { params: { period_id: periodId } })
  return response.data
}
