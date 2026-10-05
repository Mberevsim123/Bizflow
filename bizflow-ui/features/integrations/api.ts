import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type {
  CreateIntegrationConfigRequest,
  CreateIntegrationRequest,
  CreateWebhookRequest,
  DeliverWebhookRequest,
  Integration,
  IntegrationConfig,
  IntegrationDetail,
  IntegrationFilters,
  IntegrationHealth,
  IntegrationPage,
  UpdateIntegrationRequest,
  UpdateWebhookRequest,
  Webhook,
  WebhookDelivery,
  WebhookDeliveryPage,
  WebhookFilters,
  WebhookPage,
} from "./types"

const BASE_PATH = "/integrations"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  )
}

export async function getIntegrations(filters?: IntegrationFilters): Promise<APIResponse<IntegrationPage>> {
  const response = await apiClient.get(BASE_PATH, { params: compactParams(filters) })
  return response.data
}

export async function getIntegration(id: string): Promise<APIResponse<IntegrationDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/${id}`)
  return response.data
}

export async function createIntegration(data: CreateIntegrationRequest): Promise<APIResponse<Integration>> {
  const response = await apiClient.post(BASE_PATH, data)
  return response.data
}

export async function updateIntegration(id: string, data: UpdateIntegrationRequest): Promise<APIResponse<Integration>> {
  const response = await apiClient.patch(`${BASE_PATH}/${id}`, data)
  return response.data
}

export async function deleteIntegration(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/${id}`)
}

export async function setIntegrationConfig(id: string, data: CreateIntegrationConfigRequest): Promise<APIResponse<IntegrationConfig>> {
  const response = await apiClient.post(`${BASE_PATH}/${id}/configs`, data)
  return response.data
}

export async function getIntegrationConfigs(id: string): Promise<APIResponse<IntegrationConfig[]>> {
  const response = await apiClient.get(`${BASE_PATH}/${id}/configs`)
  return response.data
}

export async function getAllIntegrationHealth(): Promise<APIResponse<IntegrationHealth[]>> {
  const response = await apiClient.get(`${BASE_PATH}/health/all`)
  return response.data
}

export async function getIntegrationHealth(id: string): Promise<APIResponse<IntegrationHealth>> {
  const response = await apiClient.get(`${BASE_PATH}/${id}/health`)
  return response.data
}

export async function getWebhooks(filters?: WebhookFilters): Promise<APIResponse<WebhookPage>> {
  const response = await apiClient.get(`${BASE_PATH}/webhooks`, { params: compactParams(filters) })
  return response.data
}

export async function getWebhook(id: string): Promise<APIResponse<Webhook>> {
  const response = await apiClient.get(`${BASE_PATH}/webhooks/${id}`)
  return response.data
}

export async function createWebhook(data: CreateWebhookRequest): Promise<APIResponse<Webhook>> {
  const response = await apiClient.post(`${BASE_PATH}/webhooks`, data)
  return response.data
}

export async function updateWebhook(id: string, data: UpdateWebhookRequest): Promise<APIResponse<Webhook>> {
  const response = await apiClient.patch(`${BASE_PATH}/webhooks/${id}`, data)
  return response.data
}

export async function deleteWebhook(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/webhooks/${id}`)
}

export async function deliverWebhook(id: string, data: DeliverWebhookRequest): Promise<APIResponse<WebhookDelivery>> {
  const response = await apiClient.post(`${BASE_PATH}/webhooks/${id}/deliver`, data)
  return response.data
}

export async function getWebhookDeliveries(id: string, params?: { page?: number; page_size?: number }): Promise<APIResponse<WebhookDeliveryPage>> {
  const response = await apiClient.get(`${BASE_PATH}/webhooks/${id}/deliveries`, { params: compactParams(params) })
  return response.data
}
