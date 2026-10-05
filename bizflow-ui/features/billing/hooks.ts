"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { billingKeys } from "./constants"
import * as api from "./api"
import type {
  CreateInvoiceRequest,
  CreatePlanRequest,
  CreateSubscriptionRequest,
  ExternalInvoicePaymentInitializeRequest,
  InvoiceFilters,
  PaymentFilters,
  PaymentRequest,
  PlanFilters,
  SubscriptionFilters,
  UpdatePlanRequest,
  UpdateSubscriptionRequest,
} from "./types"

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void
  onError?: (error: Error, variables: TVariables) => void
}

type UpdatePlanVariables = { id: string; data: UpdatePlanRequest }
type UpdateSubscriptionVariables = { id: string; data: UpdateSubscriptionRequest }
type TrackUsageVariables = { id: string; metric: string; amount: number }
type InitializeExternalInvoicePaymentVariables = { id: string; data: ExternalInvoicePaymentInitializeRequest }
type VerifyExternalInvoicePaymentVariables = { invoiceId: string; transactionId: string }

const STALE_TIME = 1000 * 60

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

function invalidateBilling(queryClient: ReturnType<typeof useQueryClient>, organizationId: string) {
  queryClient.invalidateQueries({ queryKey: billingKeys.tenant(organizationId) })
}

export function useBillingSummary() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.summary(organizationId),
    queryFn: async () => (await api.getBillingSummary()).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function usePlans(filters?: PlanFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.plans(organizationId, filters),
    queryFn: async () => (await api.getPlans(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useSubscriptions(filters?: SubscriptionFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.subscriptions(organizationId, filters),
    queryFn: async () => (await api.getSubscriptions(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useSubscription(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.subscription(organizationId, id || ""),
    queryFn: async () => (await api.getSubscription(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useInvoices(filters?: InvoiceFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.invoices(organizationId, filters),
    queryFn: async () => (await api.getInvoices(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useInvoice(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.invoice(organizationId, id || ""),
    queryFn: async () => (await api.getInvoice(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function usePayments(filters?: PaymentFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.payments(organizationId, filters),
    queryFn: async () => (await api.getPayments(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useUsage(subscriptionId?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: billingKeys.usage(organizationId, subscriptionId || ""),
    queryFn: async () => (await api.getUsage(subscriptionId || "", { page: 1, page_size: 50 })).data,
    enabled: Boolean(organizationId && subscriptionId),
    staleTime: STALE_TIME,
  })
}

export function useUsageLimits(subscriptionId?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: [...billingKeys.usage(organizationId, subscriptionId || ""), "limits"],
    queryFn: async () => (await api.getUsageLimits(subscriptionId || "")).data,
    enabled: Boolean(organizationId && subscriptionId),
    staleTime: STALE_TIME,
  })
}

export function useCreatePlan(options?: MutationOptions<Awaited<ReturnType<typeof api.createPlan>>, CreatePlanRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createPlan,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Plan created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create plan", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdatePlan(options?: MutationOptions<Awaited<ReturnType<typeof api.updatePlan>>, UpdatePlanVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updatePlan>>, Error, UpdatePlanVariables>({
    mutationFn: ({ id, data }) => api.updatePlan(id, data),
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      queryClient.setQueryData(billingKeys.plan(organizationId, variables.id), data.data)
      toast.success("Plan updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update plan", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeletePlan(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deletePlan,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Plan deleted", "The plan was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete plan", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCreateSubscription(options?: MutationOptions<Awaited<ReturnType<typeof api.createSubscription>>, CreateSubscriptionRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createSubscription,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Subscription created", data.data.customer_name || data.data.customer_id)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create subscription", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateSubscription(options?: MutationOptions<Awaited<ReturnType<typeof api.updateSubscription>>, UpdateSubscriptionVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateSubscription>>, Error, UpdateSubscriptionVariables>({
    mutationFn: ({ id, data }) => api.updateSubscription(id, data),
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      queryClient.setQueryData(billingKeys.subscription(organizationId, variables.id), data.data)
      toast.success("Subscription updated", data.data.customer_name || data.data.customer_id)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update subscription", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useSubscriptionAction(action: "cancel" | "pause" | "resume", options?: MutationOptions<Awaited<ReturnType<typeof api.cancelSubscription>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  const mutationFn = action === "cancel" ? api.cancelSubscription : action === "pause" ? api.pauseSubscription : api.resumeSubscription
  const pastTense = action === "cancel" ? "cancelled" : action === "pause" ? "paused" : "resumed"
  return useMutation({
    mutationFn,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success(`Subscription ${pastTense}`, data.data.customer_name || data.data.customer_id)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error(`Failed to ${action} subscription`, error)
      options?.onError?.(error, variables)
    },
  })
}

export function useTrackUsage(options?: MutationOptions<Awaited<ReturnType<typeof api.trackUsage>>, TrackUsageVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.trackUsage>>, Error, TrackUsageVariables>({
    mutationFn: ({ id, metric, amount }) => api.trackUsage(id, metric, amount),
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      queryClient.invalidateQueries({ queryKey: billingKeys.usage(organizationId, variables.id) })
      toast.success("Usage tracked", data.data.metric)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to track usage", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCreateInvoice(options?: MutationOptions<Awaited<ReturnType<typeof api.createInvoice>>, CreateInvoiceRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createInvoice,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Invoice created", data.data.invoice_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create invoice", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useSendInvoice(options?: MutationOptions<Awaited<ReturnType<typeof api.sendInvoice>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.sendInvoice,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Invoice sent", data.data.invoice_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to send invoice", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useInitializeExternalInvoicePayment(options?: MutationOptions<Awaited<ReturnType<typeof api.initializeExternalInvoicePayment>>, InitializeExternalInvoicePaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.initializeExternalInvoicePayment>>, Error, InitializeExternalInvoicePaymentVariables>({
    mutationFn: ({ id, data }) => api.initializeExternalInvoicePayment(id, data),
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("External payment initialized", data.data.invoice.invoice_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to initialize external payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useVerifyExternalInvoicePayment(options?: MutationOptions<Awaited<ReturnType<typeof api.verifyExternalInvoicePayment>>, VerifyExternalInvoicePaymentVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.verifyExternalInvoicePayment>>, Error, VerifyExternalInvoicePaymentVariables>({
    mutationFn: ({ invoiceId, transactionId }) => api.verifyExternalInvoicePayment(invoiceId, transactionId),
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("External payment verified", data.data.payment.status)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to verify external payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useRecordPayment(options?: MutationOptions<Awaited<ReturnType<typeof api.recordPayment>>, PaymentRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.recordPayment,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Payment recorded", data.data.payment_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to record payment", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useRefundPayment(options?: MutationOptions<Awaited<ReturnType<typeof api.refundPayment>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.refundPayment,
    onSuccess: (data, variables) => {
      invalidateBilling(queryClient, organizationId)
      toast.success("Payment refunded", data.data.payment_number)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to refund payment", error)
      options?.onError?.(error, variables)
    },
  })
}
