import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"

export type IntegrationType =
  | "payment"
  | "email"
  | "sms"
  | "crm"
  | "erp"
  | "ecommerce"
  | "marketing"
  | "analytics"
  | "storage"
  | "ai"
  | "authentication"
  | "webhook"
  | "other"

export type IntegrationStatus = "active" | "inactive" | "error" | "pending" | "configured" | "disabled"
export type WebhookDeliveryStatus = "pending" | "delivered" | "failed" | "retrying" | "expired"

export interface Integration {
  id: string
  organization_id: string
  name: string
  type: IntegrationType
  provider: string
  status: IntegrationStatus
  is_enabled: boolean
  config: Record<string, unknown> | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface IntegrationConfig {
  id: string
  integration_id: string
  key: string
  value: string | null
  is_secret: boolean
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface Webhook {
  id: string
  organization_id: string
  integration_id: string | null
  name: string
  url: string
  events: string[]
  is_active: boolean
  retry_count: number
  timeout_seconds: number
  headers: Record<string, string> | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface WebhookDelivery {
  id: string
  webhook_id: string
  event: string
  response_status: number | null
  response_body: string | null
  error: string | null
  attempts: number
  status: WebhookDeliveryStatus
  idempotency_key: string | null
  next_retry_at: string | null
  delivered_at: string | null
  created_at: string
}

export interface IntegrationDetail extends Integration {
  configs: IntegrationConfig[]
  webhooks: Webhook[]
}

export interface IntegrationHealth {
  integration_id: string
  name: string
  status: IntegrationStatus
  is_enabled: boolean
  last_check: string | null
  error: string | null
  metadata?: Record<string, unknown> | null
}

export interface IntegrationFilters extends PaginationParams {
  integration_type?: IntegrationType | "all"
  status?: IntegrationStatus | "all"
  is_enabled?: boolean | "all"
  search?: string
}

export interface WebhookFilters extends PaginationParams {
  is_active?: boolean | "all"
  integration_id?: string
}

export type IntegrationPage = PaginatedResponse<Integration>
export type WebhookPage = PaginatedResponse<Webhook>
export type WebhookDeliveryPage = PaginatedResponse<WebhookDelivery>

export interface CreateIntegrationRequest {
  name: string
  type: IntegrationType
  provider: string
  config?: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export interface UpdateIntegrationRequest {
  name?: string
  status?: IntegrationStatus
  is_enabled?: boolean
  config?: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export interface CreateIntegrationConfigRequest {
  key: string
  value: string
  is_secret?: boolean
}

export interface CreateWebhookRequest {
  name: string
  url: string
  events: string[]
  integration_id?: string
  secret?: string
  is_active?: boolean
  retry_count?: number
  timeout_seconds?: number
  headers?: Record<string, string>
  metadata?: Record<string, unknown>
}

export type UpdateWebhookRequest = Partial<Omit<CreateWebhookRequest, "integration_id">>

export interface DeliverWebhookRequest {
  event: string
  payload: Record<string, unknown>
  idempotency_key?: string
}
