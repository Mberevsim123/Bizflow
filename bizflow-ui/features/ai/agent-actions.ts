import type { QueryClient, QueryKey } from "@tanstack/react-query"

import type { IChatResponse } from "./types"

export type AgentDomain =
  | "catalog"
  | "inventory"
  | "sales"
  | "analytics"
  | "finance"
  | "crm"
  | "purchasing"
  | "audit"
  | "payments"
  | "billing"
  | "integrations"
  | "marketplace"

export type AgentActionResultType =
  | "form_draft"
  | "analysis"
  | "navigation"
  | "execution"
  | "confirmation_required"
  | "error"

export interface AgentDomainContext {
  domain: AgentDomain
  resource: string
  action: string
  resourceId?: string
  selectedResourceIds?: string[]
  route?: string
  routeId?: string
  formContext?: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export interface AgentActionRequest {
  context: AgentDomainContext
  input?: Record<string, unknown>
  prompt?: string
  conversationId?: string | null
  useRag?: boolean
}

export interface AgentNavigationTarget {
  target: AgentRouteId
  params?: Record<string, string>
  query?: Record<string, string>
}

interface BaseAgentActionResult {
  status: "success" | "needs_input" | "confirmation_required" | "error"
  type: AgentActionResultType
  resource?: string
  message?: string
  warnings?: string[]
}

export interface AgentFormDraftResult<TDraft extends Record<string, unknown> = Record<string, unknown>>
  extends BaseAgentActionResult {
  status: "success" | "needs_input" | "error"
  type: "form_draft"
  data: TDraft
  validation_errors?: Record<string, string[]>
}

export interface AgentAnalysisResult extends BaseAgentActionResult {
  status: "success" | "needs_input" | "error"
  type: "analysis"
  data: Record<string, unknown>
  summary?: string
  recommendations?: Array<Record<string, unknown>>
}

export interface AgentNavigationResult extends BaseAgentActionResult {
  status: "success"
  type: "navigation"
  navigation: AgentNavigationTarget
}

export interface AgentExecutionResult extends BaseAgentActionResult {
  status: "success"
  type: "execution"
  data: Record<string, unknown>
  affected?: AgentAffectedResource[]
}

export interface AgentConfirmationRequiredResult extends BaseAgentActionResult {
  status: "confirmation_required"
  type: "confirmation_required"
  toolCallId: string
  toolName?: string
  data?: Record<string, unknown>
}

export interface AgentErrorResult extends BaseAgentActionResult {
  status: "error"
  type: "error"
  error: string
}

export type AgentActionResult<TDraft extends Record<string, unknown> = Record<string, unknown>> =
  | AgentFormDraftResult<TDraft>
  | AgentAnalysisResult
  | AgentNavigationResult
  | AgentExecutionResult
  | AgentConfirmationRequiredResult
  | AgentErrorResult

export interface AgentActionResponse<TDraft extends Record<string, unknown> = Record<string, unknown>> {
  result: AgentActionResult<TDraft>
  chatResponse: IChatResponse
}

export interface AgentAffectedResource {
  domain?: AgentDomain
  resource: string
  id?: string
  operation?: "create" | "update" | "delete" | "read"
}

export type AgentRouteId =
  | "catalog.dashboard"
  | "catalog.products"
  | "catalog.products.create"
  | "catalog.products.detail"
  | "catalog.categories"
  | "catalog.categories.create"
  | "catalog.categories.detail"
  | "catalog.priceLists"
  | "catalog.priceLists.create"
  | "catalog.priceLists.detail"
  | "inventory.dashboard"
  | "inventory.balances"
  | "inventory.movements"
  | "inventory.movements.create"
  | "inventory.reservations"
  | "inventory.reservations.create"
  | "inventory.transfers"
  | "inventory.transfers.create"
  | "inventory.counts"
  | "inventory.counts.create"
  | "inventory.alerts"
  | "sales.dashboard"
  | "sales.orders"
  | "sales.orders.create"
  | "sales.orders.detail"
  | "sales.quotations"
  | "sales.quotations.create"
  | "sales.quotations.detail"
  | "crm.dashboard"
  | "crm.customers"
  | "crm.customers.create"
  | "crm.customers.detail"
  | "crm.suppliers"
  | "crm.suppliers.create"
  | "crm.suppliers.detail"
  | "crm.opportunities"
  | "crm.opportunities.create"
  | "crm.opportunities.detail"
  | "purchasing.dashboard"
  | "purchasing.orders"
  | "purchasing.orders.create"
  | "purchasing.orders.detail"
  | "purchasing.requisitions"
  | "purchasing.requisitions.detail"
  | "finance.dashboard"
  | "finance.accounts"
  | "finance.periods"
  | "finance.receivables"
  | "finance.payables"
  | "finance.trialBalance"
  | "analytics.dashboard"
  | "analytics.reports"
  | "analytics.dashboards"
  | "analytics.schedules"
  | "audit.logs"
  | "payments.dashboard"
  | "billing.dashboard"
  | "billing.plans"
  | "billing.subscriptions"
  | "billing.invoices"
  | "integrations.dashboard"
  | "integrations.webhooks"
  | "marketplace.dashboard"
  | "marketplace.businesses"
  | "marketplace.products"
  | "marketplace.products.detail"
  | "marketplace.orders"
  | "marketplace.cart"

type RouteBuilder = string | ((params?: Record<string, string>) => string)

export const agentRouteRegistry: Record<AgentRouteId, RouteBuilder> = {
  "catalog.dashboard": "/catalog",
  "catalog.products": "/catalog/products",
  "catalog.products.create": "/catalog/products/create",
  "catalog.products.detail": (params) => `/catalog/products/${requireRouteParam(params, "id")}`,
  "catalog.categories": "/catalog/categories",
  "catalog.categories.create": "/catalog/categories/create",
  "catalog.categories.detail": (params) => `/catalog/categories/${requireRouteParam(params, "id")}`,
  "catalog.priceLists": "/catalog/price-lists",
  "catalog.priceLists.create": "/catalog/price-lists/create",
  "catalog.priceLists.detail": (params) => `/catalog/price-lists/${requireRouteParam(params, "id")}`,
  "inventory.dashboard": "/inventory",
  "inventory.balances": "/inventory/balances",
  "inventory.movements": "/inventory/movements",
  "inventory.movements.create": "/inventory/movements/create",
  "inventory.reservations": "/inventory/reservations",
  "inventory.reservations.create": "/inventory/reservations/create",
  "inventory.transfers": "/inventory/transfers",
  "inventory.transfers.create": "/inventory/transfers/create",
  "inventory.counts": "/inventory/counts",
  "inventory.counts.create": "/inventory/counts/create",
  "inventory.alerts": "/inventory/alerts",
  "sales.dashboard": "/sales",
  "sales.orders": "/sales/orders",
  "sales.orders.create": "/sales/orders/create",
  "sales.orders.detail": (params) => `/sales/orders/${requireRouteParam(params, "id")}`,
  "sales.quotations": "/sales/quotations",
  "sales.quotations.create": "/sales/quotations/create",
  "sales.quotations.detail": (params) => `/sales/quotations/${requireRouteParam(params, "id")}`,
  "crm.dashboard": "/crm",
  "crm.customers": "/crm/customers",
  "crm.customers.create": "/crm/customers/create",
  "crm.customers.detail": (params) => `/crm/customers/${requireRouteParam(params, "id")}`,
  "crm.suppliers": "/crm/suppliers",
  "crm.suppliers.create": "/crm/suppliers/create",
  "crm.suppliers.detail": (params) => `/crm/suppliers/${requireRouteParam(params, "id")}`,
  "crm.opportunities": "/crm/opportunities",
  "crm.opportunities.create": "/crm/opportunities/create",
  "crm.opportunities.detail": (params) => `/crm/opportunities/${requireRouteParam(params, "id")}`,
  "purchasing.dashboard": "/purchasing",
  "purchasing.orders": "/purchasing/orders",
  "purchasing.orders.create": "/purchasing/orders/create",
  "purchasing.orders.detail": (params) => `/purchasing/orders/${requireRouteParam(params, "id")}`,
  "purchasing.requisitions": "/purchasing/requisitions",
  "purchasing.requisitions.detail": (params) => `/purchasing/requisitions/${requireRouteParam(params, "id")}`,
  "finance.dashboard": "/finance",
  "finance.accounts": "/finance/accounts",
  "finance.periods": "/finance/periods",
  "finance.receivables": "/finance/receivables",
  "finance.payables": "/finance/payables",
  "finance.trialBalance": "/finance/trial-balance",
  "analytics.dashboard": "/analytics",
  "analytics.reports": "/analytics/reports",
  "analytics.dashboards": "/analytics/dashboards",
  "analytics.schedules": "/analytics/schedules",
  "audit.logs": "/audit",
  "payments.dashboard": "/payments",
  "billing.dashboard": "/billing",
  "billing.plans": "/billing/plans",
  "billing.subscriptions": "/billing/subscriptions",
  "billing.invoices": "/billing/invoices",
  "integrations.dashboard": "/integrations",
  "integrations.webhooks": "/integrations/webhooks",
  "marketplace.dashboard": "/marketplace",
  "marketplace.businesses": "/businesses",
  "marketplace.products": "/products",
  "marketplace.products.detail": (params) => `/products/${requireRouteParam(params, "id")}`,
  "marketplace.orders": "/orders",
  "marketplace.cart": "/cart",
}

export function resolveAgentRoute(target: AgentNavigationTarget): string {
  const builder = agentRouteRegistry[target.target]
  const route = typeof builder === "function" ? builder(target.params) : builder
  const search = new URLSearchParams(target.query ?? {})
  const queryString = search.toString()

  return queryString ? `${route}?${queryString}` : route
}

export function buildAgentActionMessage(request: AgentActionRequest): string {
  const payload = {
    domain: request.context.domain,
    resource: request.context.resource,
    action: request.context.action,
    input: request.input ?? {},
  }

  return [
    request.prompt?.trim() || "Execute this BizFlow domain workflow AI action.",
    "Use the existing domain agent and its allowed tools.",
    "Return one structured JSON object only. Do not wrap it in markdown.",
    'The object must include "status" and "type".',
    `Action payload: ${JSON.stringify(payload)}`,
  ].join("\n")
}

export function buildAgentActionChatContext(request: AgentActionRequest): Record<string, unknown> {
  return {
    domain: request.context.domain,
    module: request.context.domain,
    resource: request.context.resource,
    action: request.context.action,
    resource_id: request.context.resourceId,
    selected_resource_ids: request.context.selectedResourceIds,
    route: request.context.route,
    route_id: request.context.routeId,
    form_context: request.context.formContext,
    metadata: request.context.metadata,
    agent_action: true,
  }
}

export function extractAgentActionResult<TDraft extends Record<string, unknown> = Record<string, unknown>>(
  response: IChatResponse
): AgentActionResult<TDraft> {
  const confirmation = response.tool_calls?.find(
    (toolCall) => toolCall.status === "confirmation_required"
  )

  if (confirmation) {
    return {
      status: "confirmation_required",
      type: "confirmation_required",
      toolCallId: confirmation.id,
      toolName: confirmation.tool_name,
      data: isRecord(confirmation.result?.proposed_arguments)
        ? confirmation.result.proposed_arguments
        : confirmation.arguments,
      message: "This action requires confirmation before it can continue.",
    }
  }

  const completedToolResult = response.tool_calls?.find(
    (toolCall) => (toolCall.status === "completed" || toolCall.status === "success") && isRecord(toolCall.result)
  )?.result

  const structuredToolResult = parseAgentActionResult<TDraft>(completedToolResult)

  if (structuredToolResult) {
    return structuredToolResult
  }

  const structuredMessageResult = parseAgentActionResult<TDraft>(
    parseJsonObject(response.message.content)
  )

  if (structuredMessageResult) {
    return structuredMessageResult
  }

  return {
    status: "error",
    type: "error",
    error: "The agent response did not match the expected structured action contract.",
    message: response.message.content,
  }
}

export function mergeFormDraft<TValues extends Record<string, unknown>>(
  currentValues: TValues,
  draft: Partial<TValues>,
  options: { replaceExisting?: boolean } = {}
): TValues {
  const replaceExisting = options.replaceExisting ?? false
  const merged = { ...currentValues }

  for (const [key, value] of Object.entries(draft) as Array<[keyof TValues, unknown]>) {
    if (value === undefined) {
      continue
    }

    if (!replaceExisting && hasMeaningfulValue(merged[key])) {
      continue
    }

    merged[key] = value as TValues[keyof TValues]
  }

  return merged
}

export async function invalidateAgentActionQueries(
  queryClient: QueryClient,
  context: AgentDomainContext,
  result?: AgentActionResult,
  organizationId?: string | null
): Promise<void> {
  const queryKeys = getAgentActionInvalidationKeys(context, result, organizationId)

  await Promise.all(
    queryKeys.map((queryKey) =>
      queryClient.invalidateQueries({
        queryKey,
      })
    )
  )
}

export function getAgentActionInvalidationKeys(
  context: AgentDomainContext,
  result?: AgentActionResult,
  organizationId?: string | null
): QueryKey[] {
  if (result?.type !== "execution") {
    return []
  }

  const resources = result.affected?.length
    ? result.affected
    : [
        {
          domain: context.domain,
          resource: context.resource,
          id: context.resourceId,
        },
      ]

  const keys: QueryKey[] = []

  for (const resource of resources) {
    keys.push(...keysForAffectedResource(resource, context.domain, organizationId))
  }

  return uniqueQueryKeys(keys)
}

function keysForAffectedResource(
  resource: AgentAffectedResource,
  fallbackDomain: AgentDomain,
  organizationId?: string | null
): QueryKey[] {
  const domain = resource.domain ?? fallbackDomain
  const id = resource.id
  const org = organizationId || "no-org"

  switch (domain) {
    case "catalog":
      if (resource.resource === "product") {
        return id
          ? [["catalog", "products"], ["catalog", "products", "detail", id]]
          : [["catalog", "products"]]
      }
      if (resource.resource === "category") {
        return id
          ? [["catalog", "categories"], ["catalog", "categories", "detail", id]]
          : [["catalog", "categories"]]
      }
      return [["catalog"]]
    case "inventory":
      return [["inventory"]]
    case "sales":
      return [["sales"]]
    case "crm":
      return [["crm"]]
    case "purchasing":
      return [["purchasing"]]
    case "finance":
      return [["finance", org]]
    case "analytics":
      return [["analytics", org]]
    case "audit":
      return [["audit", org]]
    case "payments":
      return [["payments", org]]
    case "billing":
      return [["billing", org]]
    case "integrations":
      return [["integrations", org]]
    case "marketplace":
      return [["marketplace"]]
    default:
      return []
  }
}

function parseAgentActionResult<TDraft extends Record<string, unknown>>(
  value: unknown
): AgentActionResult<TDraft> | null {
  if (!isRecord(value)) {
    return null
  }

  if (value.status === "error" && value.type === "error" && typeof value.error === "string") {
    return value as unknown as AgentErrorResult
  }

  if (value.status === "confirmation_required" && value.type === "confirmation_required") {
    const toolCallId = value.toolCallId ?? value.tool_call_id

    if (typeof toolCallId === "string") {
      return {
        status: "confirmation_required",
        type: "confirmation_required",
        toolCallId,
        toolName: typeof value.toolName === "string" ? value.toolName : undefined,
        data: isRecord(value.data) ? value.data : undefined,
        message: typeof value.message === "string" ? value.message : undefined,
      }
    }
  }

  if (value.status !== "success" && value.status !== "needs_input") {
    return null
  }

  if (value.type === "form_draft" && isRecord(value.data)) {
    return value as unknown as AgentFormDraftResult<TDraft>
  }

  if (value.type === "analysis" && isRecord(value.data)) {
    return value as unknown as AgentAnalysisResult
  }

  if (value.status === "success" && value.type === "navigation" && isNavigation(value.navigation)) {
    return value as unknown as AgentNavigationResult
  }

  if (value.status === "success" && value.type === "execution" && isRecord(value.data)) {
    return value as unknown as AgentExecutionResult
  }

  return null
}

function parseJsonObject(value: string): unknown {
  const trimmed = value.trim()
  const fenced = trimmed.match(/```(?:json)?\s*([\s\S]*?)\s*```/i)
  const candidate = fenced?.[1]?.trim() ?? extractJsonObjectCandidate(trimmed)

  if (!candidate) {
    return null
  }

  try {
    const parsed = JSON.parse(candidate)
    return isRecord(parsed) ? parsed : null
  } catch {
    return null
  }
}

function extractJsonObjectCandidate(value: string): string | null {
  if (value.startsWith("{") && value.endsWith("}")) {
    return value
  }

  const start = value.indexOf("{")
  const end = value.lastIndexOf("}")

  if (start === -1 || end === -1 || end <= start) {
    return null
  }

  return value.slice(start, end + 1)
}

function isNavigation(value: unknown): value is AgentNavigationTarget {
  return (
    isRecord(value) &&
    typeof value.target === "string" &&
    Object.hasOwn(agentRouteRegistry, value.target)
  )
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value)
}

function hasMeaningfulValue(value: unknown): boolean {
  if (value === undefined || value === null) {
    return false
  }

  if (typeof value === "string") {
    return value.trim().length > 0
  }

  if (Array.isArray(value)) {
    return value.length > 0
  }

  if (typeof value === "object") {
    return Object.keys(value).length > 0
  }

  return true
}

function requireRouteParam(params: Record<string, string> | undefined, name: string): string {
  const value = params?.[name]

  if (!value) {
    throw new Error(`Missing route parameter "${name}".`)
  }

  return encodeURIComponent(value)
}

function uniqueQueryKeys(keys: QueryKey[]): QueryKey[] {
  const seen = new Set<string>()
  const unique: QueryKey[] = []

  for (const key of keys) {
    const signature = JSON.stringify(key)

    if (seen.has(signature)) {
      continue
    }

    seen.add(signature)
    unique.push(key)
  }

  return unique
}
