"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { financeKeys } from "./constants"
import * as api from "./api"
import type {
  AccountFilters,
  CreateAccountRequest,
  CreateFinancialPeriodRequest,
  CreateJournalEntryRequest,
  CreatePayableRequest,
  CreateReceivableRequest,
  JournalEntryFilters,
  PayableFilters,
  PaymentRequest,
  PeriodFilters,
  ReceivableFilters,
  UpdateAccountRequest,
} from "./types"

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void
  onError?: (error: Error, variables: TVariables) => void
}

type UpdateAccountVariables = { id: string; data: UpdateAccountRequest }
type PaymentVariables = { id: string; data: PaymentRequest }

const STALE_TIME = 1000 * 60 * 3
const SHORT_STALE_TIME = 1000 * 45

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

function invalidateFinance(queryClient: ReturnType<typeof useQueryClient>, organizationId: string) {
  queryClient.invalidateQueries({ queryKey: financeKeys.tenant(organizationId) })
}

export function useAccounts(filters?: AccountFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.accountsList(organizationId, filters),
    queryFn: async () => (await api.getAccounts(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useAccountTree() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.accountsTree(organizationId),
    queryFn: async () => (await api.getAccountTree()).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useAccount(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.accountDetail(organizationId, id || ""),
    queryFn: async () => (await api.getAccount(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useCreateAccount(options?: MutationOptions<Awaited<ReturnType<typeof api.createAccount>>, CreateAccountRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.createAccount,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Account created", `${data.data.code} ${data.data.name} is ready`)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create account", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateAccount(options?: MutationOptions<Awaited<ReturnType<typeof api.updateAccount>>, UpdateAccountVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation<Awaited<ReturnType<typeof api.updateAccount>>, Error, UpdateAccountVariables>({
    mutationFn: ({ id, data }) => api.updateAccount(id, data),
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      queryClient.setQueryData(financeKeys.accountDetail(organizationId, variables.id), data.data)
      toast.success("Account updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update account", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteAccount(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.deleteAccount,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Account deleted", "The account was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete account", error)
      options?.onError?.(error, variables)
    },
  })
}

export function usePeriods(filters?: PeriodFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.periodsList(organizationId, filters),
    queryFn: async () => (await api.getPeriods(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useCurrentPeriod() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.currentPeriod(organizationId),
    queryFn: async () => (await api.getCurrentPeriod()).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useCreatePeriod(options?: MutationOptions<Awaited<ReturnType<typeof api.createPeriod>>, CreateFinancialPeriodRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.createPeriod,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Period created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create period", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useClosePeriod(options?: MutationOptions<Awaited<ReturnType<typeof api.closePeriod>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.closePeriod,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Period closed", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to close period", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useJournalEntries(filters: JournalEntryFilters | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.journalsList(organizationId, filters || undefined),
    queryFn: async () => (await api.getJournalEntries(filters as JournalEntryFilters)).data,
    enabled: Boolean(organizationId && filters?.period_id),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useJournalEntry(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.journalDetail(organizationId, id || ""),
    queryFn: async () => (await api.getJournalEntry(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useCreateJournalEntry(options?: MutationOptions<Awaited<ReturnType<typeof api.createJournalEntry>>, CreateJournalEntryRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.createJournalEntry,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Journal entry created", data.data.entry_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create journal entry", error)
      options?.onError?.(error, variables)
    },
  })
}

export function usePostJournalEntry(options?: MutationOptions<Awaited<ReturnType<typeof api.postJournalEntry>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.postJournalEntry,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Journal entry posted", data.data.entry_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to post journal entry", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCancelJournalEntry(options?: MutationOptions<Awaited<ReturnType<typeof api.cancelJournalEntry>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.cancelJournalEntry,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Journal entry cancelled", data.data.entry_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to cancel journal entry", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useReceivables(filters?: ReceivableFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.receivablesList(organizationId, filters),
    queryFn: async () => (await api.getReceivables(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useOverdueReceivables() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.receivablesOverdue(organizationId),
    queryFn: async () => (await api.getOverdueReceivables()).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useCreateReceivable(options?: MutationOptions<Awaited<ReturnType<typeof api.createReceivable>>, CreateReceivableRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.createReceivable,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Receivable created", data.data.reference_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create receivable", error)
      options?.onError?.(error, variables)
    },
  })
}

export function usePayReceivable(options?: MutationOptions<Awaited<ReturnType<typeof api.payReceivable>>, PaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation<Awaited<ReturnType<typeof api.payReceivable>>, Error, PaymentVariables>({
    mutationFn: ({ id, data }) => api.payReceivable(id, data),
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Payment recorded", data.data.receivable.reference_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to record payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function usePayables(filters?: PayableFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.payablesList(organizationId, filters),
    queryFn: async () => (await api.getPayables(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useOverduePayables() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.payablesOverdue(organizationId),
    queryFn: async () => (await api.getOverduePayables()).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useCreatePayable(options?: MutationOptions<Awaited<ReturnType<typeof api.createPayable>>, CreatePayableRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation({
    mutationFn: api.createPayable,
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Payable created", data.data.reference_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create payable", error)
      options?.onError?.(error, variables)
    },
  })
}

export function usePayPayable(options?: MutationOptions<Awaited<ReturnType<typeof api.payPayable>>, PaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()

  return useMutation<Awaited<ReturnType<typeof api.payPayable>>, Error, PaymentVariables>({
    mutationFn: ({ id, data }) => api.payPayable(id, data),
    onSuccess: (data, variables) => {
      invalidateFinance(queryClient, organizationId)
      toast.success("Payment recorded", data.data.payable.reference_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to record payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useTrialBalance(periodId?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: financeKeys.trialBalance(organizationId, periodId || undefined),
    queryFn: async () => (await api.getTrialBalance(periodId || "")).data,
    enabled: Boolean(organizationId && periodId),
    staleTime: SHORT_STALE_TIME,
  })
}
