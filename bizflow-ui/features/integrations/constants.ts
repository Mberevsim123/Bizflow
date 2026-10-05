import type { Route } from "next"
import type { IntegrationStatus, IntegrationType } from "./types"

const integrationRoute = (path: string) => path as Route

export const INTEGRATION_ROUTES = {
  INDEX: integrationRoute("/integrations"),
  WEBHOOKS: integrationRoute("/integrations/webhooks"),
} as const

export const INTEGRATION_PERMISSIONS = {
  INTEGRATION_CREATE: "integrations.integration.create",
  INTEGRATION_READ: "integrations.integration.read",
  INTEGRATION_UPDATE: "integrations.integration.update",
  INTEGRATION_DELETE: "integrations.integration.delete",
  CONFIG_READ: "integrations.config.read",
  CONFIG_MANAGE: "integrations.config.manage",
  WEBHOOK_CREATE: "integrations.webhook.create",
  WEBHOOK_READ: "integrations.webhook.read",
  WEBHOOK_UPDATE: "integrations.webhook.update",
  WEBHOOK_DELETE: "integrations.webhook.delete",
  WEBHOOK_TRIGGER: "integrations.webhook.trigger",
  HEALTH_READ: "integrations.health.read",
} as const

export const INTEGRATION_TYPES: { value: IntegrationType; label: string }[] = [
  { value: "payment", label: "Payment" },
  { value: "email", label: "Email" },
  { value: "sms", label: "SMS" },
  { value: "crm", label: "CRM" },
  { value: "erp", label: "ERP" },
  { value: "ecommerce", label: "Ecommerce" },
  { value: "marketing", label: "Marketing" },
  { value: "analytics", label: "Analytics" },
  { value: "storage", label: "Storage" },
  { value: "ai", label: "AI" },
  { value: "authentication", label: "Authentication" },
  { value: "webhook", label: "Webhook" },
  { value: "other", label: "Other" },
]

export const INTEGRATION_STATUSES: { value: IntegrationStatus; label: string }[] = [
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
  { value: "error", label: "Error" },
  { value: "pending", label: "Pending" },
  { value: "configured", label: "Configured" },
  { value: "disabled", label: "Disabled" },
]

export const WEBHOOK_EVENTS = [
  "order.created",
  "order.updated",
  "order.cancelled",
  "order.shipped",
  "order.delivered",
  "invoice.created",
  "invoice.paid",
  "invoice.overdue",
  "customer.created",
  "customer.updated",
  "product.created",
  "product.updated",
  "product.low_stock",
  "inventory.updated",
  "stock_transfer.completed",
  "payment.received",
  "payment.refunded",
  "system.alert",
  "system.error",
] as const

export const integrationsKeys = {
  all: ["integrations"] as const,
  tenant: (organizationId: string | null | undefined) => [...integrationsKeys.all, organizationId || "no-org"] as const,
  list: (organizationId: string | null | undefined, filters?: object) => [...integrationsKeys.tenant(organizationId), "list", filters || {}] as const,
  detail: (organizationId: string | null | undefined, id: string) => [...integrationsKeys.tenant(organizationId), "detail", id] as const,
  configs: (organizationId: string | null | undefined, id: string) => [...integrationsKeys.detail(organizationId, id), "configs"] as const,
  health: (organizationId: string | null | undefined) => [...integrationsKeys.tenant(organizationId), "health"] as const,
  webhooks: (organizationId: string | null | undefined, filters?: object) => [...integrationsKeys.tenant(organizationId), "webhooks", filters || {}] as const,
  deliveries: (organizationId: string | null | undefined, webhookId: string, filters?: object) => [...integrationsKeys.tenant(organizationId), "deliveries", webhookId, filters || {}] as const,
}

export const STATUS_TONES: Record<string, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  active: "success",
  configured: "info",
  pending: "warning",
  inactive: "secondary",
  disabled: "outline",
  error: "destructive",
  delivered: "success",
  failed: "destructive",
  retrying: "warning",
  expired: "outline",
}
