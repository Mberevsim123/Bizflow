"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { paymentKeys } from "./constants"
import * as api from "./api"
import type {
  OrganizationPaymentConfigUpsertRequest,
  OrganizationPaymentConfigRefreshRequest,
  OrganizationPaymentOnboardingRequest,
  PaymentInitializeRequest,
  PaymentReconciliationRunRequest,
  PaymentRefundRequest,
  PaymentTransactionCreateRequest,
  PaymentTransactionFilters,
} from "./types"

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void
  onError?: (error: Error, variables: TVariables) => void
}
type InitializePaymentVariables = { id: string; data: PaymentInitializeRequest }
type RefundPaymentVariables = { id: string; data: PaymentRefundRequest }

const STALE_TIME = 1000 * 60

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

function invalidatePayments(queryClient: ReturnType<typeof useQueryClient>, organizationId: string) {
  queryClient.invalidateQueries({ queryKey: paymentKeys.tenant(organizationId) })
}

export function usePaymentTransactions(filters?: PaymentTransactionFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: paymentKeys.transactions(organizationId, filters),
    queryFn: async () => (await api.getPaymentTransactions(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function usePaymentTransaction(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: paymentKeys.transaction(organizationId, id || ""),
    queryFn: async () => (await api.getPaymentTransaction(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function usePaymentConfigs() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: paymentKeys.configs(organizationId),
    queryFn: async () => (await api.getPaymentConfigs()).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function usePaymentRefunds(params?: object) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: paymentKeys.refunds(organizationId, params),
    queryFn: async () => (await api.getPaymentRefunds(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function usePaymentReconciliationRuns(params?: object) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: paymentKeys.reconciliationRuns(organizationId, params),
    queryFn: async () => (await api.getPaymentReconciliationRuns(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useCreatePaymentTransaction(options?: MutationOptions<Awaited<ReturnType<typeof api.createPaymentTransaction>>, PaymentTransactionCreateRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createPaymentTransaction,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      toast.success("Payment transaction created", data.data.internal_reference)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create payment transaction", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useInitializePaymentTransaction(options?: MutationOptions<Awaited<ReturnType<typeof api.initializePaymentTransaction>>, InitializePaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.initializePaymentTransaction>>, Error, InitializePaymentVariables>({
    mutationFn: ({ id, data }) => api.initializePaymentTransaction(id, data),
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      toast.success("Payment initialized", data.data.provider_reference || variables.id)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to initialize payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useVerifyPaymentTransaction(options?: MutationOptions<Awaited<ReturnType<typeof api.verifyPaymentTransaction>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.verifyPaymentTransaction,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      queryClient.invalidateQueries({ queryKey: paymentKeys.transaction(organizationId, variables) })
      toast.success("Payment verified", data.data.status)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to verify payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useRefundPaymentTransaction(options?: MutationOptions<Awaited<ReturnType<typeof api.refundPaymentTransaction>>, RefundPaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.refundPaymentTransaction>>, Error, RefundPaymentVariables>({
    mutationFn: ({ id, data }) => api.refundPaymentTransaction(id, data),
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      queryClient.invalidateQueries({ queryKey: paymentKeys.transaction(organizationId, variables.id) })
      toast.success("Refund submitted", data.data.refund_reference)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to submit refund", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useRunPaymentReconciliation(options?: MutationOptions<Awaited<ReturnType<typeof api.runPaymentReconciliation>>, PaymentReconciliationRunRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.runPaymentReconciliation>>, Error, PaymentReconciliationRunRequest>({
    mutationFn: api.runPaymentReconciliation,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      toast.success("Reconciliation completed", `${data.data.checked_count} checked`)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to run reconciliation", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpsertPaymentConfig(options?: MutationOptions<Awaited<ReturnType<typeof api.upsertPaymentConfig>>, OrganizationPaymentConfigUpsertRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.upsertPaymentConfig,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      queryClient.setQueryData(paymentKeys.configs(organizationId), (current: unknown) => current)
      toast.success("Payment configuration saved", data.data.provider)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to save payment configuration", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useOnboardPaymentConfig(options?: MutationOptions<Awaited<ReturnType<typeof api.onboardPaymentConfig>>, OrganizationPaymentOnboardingRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.onboardPaymentConfig,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      toast.success("Settlement account configured", data.data.subaccount_id || data.data.provider)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to configure settlement account", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useRefreshPaymentSettlement(options?: MutationOptions<Awaited<ReturnType<typeof api.refreshPaymentSettlement>>, OrganizationPaymentConfigRefreshRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.refreshPaymentSettlement,
    onSuccess: (data, variables) => {
      invalidatePayments(queryClient, organizationId)
      toast.success("Settlement status refreshed", data.data.verification_status)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to refresh settlement status", error)
      options?.onError?.(error, variables)
    },
  })
}
