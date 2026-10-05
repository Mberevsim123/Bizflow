"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { integrationsKeys } from "./constants"
import * as api from "./api"
import type {
  CreateIntegrationConfigRequest,
  CreateIntegrationRequest,
  CreateWebhookRequest,
  DeliverWebhookRequest,
  IntegrationFilters,
  UpdateIntegrationRequest,
  UpdateWebhookRequest,
  WebhookFilters,
} from "./types"

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void
  onError?: (error: Error, variables: TVariables) => void
}

type UpdateIntegrationVariables = { id: string; data: UpdateIntegrationRequest }
type SetConfigVariables = { id: string; data: CreateIntegrationConfigRequest }
type UpdateWebhookVariables = { id: string; data: UpdateWebhookRequest }
type DeliverWebhookVariables = { id: string; data: DeliverWebhookRequest }

const STALE_TIME = 1000 * 60

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

function invalidateIntegrations(queryClient: ReturnType<typeof useQueryClient>, organizationId: string) {
  queryClient.invalidateQueries({ queryKey: integrationsKeys.tenant(organizationId) })
}

export function useIntegrations(filters?: IntegrationFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: integrationsKeys.list(organizationId, filters),
    queryFn: async () => (await api.getIntegrations(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useIntegration(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: integrationsKeys.detail(organizationId, id || ""),
    queryFn: async () => (await api.getIntegration(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useIntegrationHealth() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: integrationsKeys.health(organizationId),
    queryFn: async () => (await api.getAllIntegrationHealth()).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useWebhooks(filters?: WebhookFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: integrationsKeys.webhooks(organizationId, filters),
    queryFn: async () => (await api.getWebhooks(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useWebhookDeliveries(webhookId?: string | null, params?: { page?: number; page_size?: number }) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: integrationsKeys.deliveries(organizationId, webhookId || "", params),
    queryFn: async () => (await api.getWebhookDeliveries(webhookId || "", params)).data,
    enabled: Boolean(organizationId && webhookId),
    staleTime: 1000 * 30,
  })
}

export function useCreateIntegration(options?: MutationOptions<Awaited<ReturnType<typeof api.createIntegration>>, CreateIntegrationRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createIntegration,
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      toast.success("Integration created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create integration", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateIntegration(options?: MutationOptions<Awaited<ReturnType<typeof api.updateIntegration>>, UpdateIntegrationVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateIntegration>>, Error, UpdateIntegrationVariables>({
    mutationFn: ({ id, data }) => api.updateIntegration(id, data),
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      queryClient.setQueryData(integrationsKeys.detail(organizationId, variables.id), data.data)
      toast.success("Integration updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update integration", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteIntegration(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteIntegration,
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      toast.success("Integration deleted", "The integration was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete integration", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useSetIntegrationConfig(options?: MutationOptions<Awaited<ReturnType<typeof api.setIntegrationConfig>>, SetConfigVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.setIntegrationConfig>>, Error, SetConfigVariables>({
    mutationFn: ({ id, data }) => api.setIntegrationConfig(id, data),
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      queryClient.invalidateQueries({ queryKey: integrationsKeys.configs(organizationId, variables.id) })
      toast.success("Configuration saved", data.data.key)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to save configuration", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCreateWebhook(options?: MutationOptions<Awaited<ReturnType<typeof api.createWebhook>>, CreateWebhookRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createWebhook,
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      toast.success("Webhook created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create webhook", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateWebhook(options?: MutationOptions<Awaited<ReturnType<typeof api.updateWebhook>>, UpdateWebhookVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateWebhook>>, Error, UpdateWebhookVariables>({
    mutationFn: ({ id, data }) => api.updateWebhook(id, data),
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      toast.success("Webhook updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update webhook", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteWebhook(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteWebhook,
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      toast.success("Webhook deleted", "The webhook was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete webhook", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeliverWebhook(options?: MutationOptions<Awaited<ReturnType<typeof api.deliverWebhook>>, DeliverWebhookVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.deliverWebhook>>, Error, DeliverWebhookVariables>({
    mutationFn: ({ id, data }) => api.deliverWebhook(id, data),
    onSuccess: (data, variables) => {
      invalidateIntegrations(queryClient, organizationId)
      queryClient.invalidateQueries({ queryKey: integrationsKeys.deliveries(organizationId, variables.id) })
      toast.success("Webhook delivered", data.data.status)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to deliver webhook", error)
      options?.onError?.(error, variables)
    },
  })
}
