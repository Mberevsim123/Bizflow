import type { Route } from "next"

const crmRoute = (path: string) => path as Route

// ============================================================
// FILE: features/crm/constants.ts
// ============================================================

/**
 * CRM Module Constants
 * 
 * All values match the backend UPPERCASE enum definitions.
 * Used for dropdowns, status badges, and route configuration.
 */

// ===== Customer Types =====
// Backend: CustomerTypeEnum = ["BUSINESS", "INDIVIDUAL"]
export const CUSTOMER_TYPES = [
  { value: "BUSINESS", label: "Business" },
  { value: "INDIVIDUAL", label: "Individual" },
] as const

export const CUSTOMER_TYPE_LABELS: Record<string, string> = {
  BUSINESS: "Business",
  INDIVIDUAL: "Individual",
}

// ===== Customer Status =====
// Backend: CustomerStatusEnum = ["ACTIVE", "INACTIVE", "SUSPENDED"]
export const CUSTOMER_STATUSES = [
  { value: "ACTIVE", label: "Active" },
  { value: "INACTIVE", label: "Inactive" },
  { value: "SUSPENDED", label: "Suspended" },
] as const

export const CUSTOMER_STATUS_COLORS: Record<string, string> = {
  ACTIVE: "bg-green-100 text-green-700",
  INACTIVE: "bg-gray-100 text-gray-700",
  SUSPENDED: "bg-red-100 text-red-700",
}

export const CUSTOMER_STATUS_LABELS: Record<string, string> = {
  ACTIVE: "Active",
  INACTIVE: "Inactive",
  SUSPENDED: "Suspended",
}

// ===== Payment Terms =====
// Backend: PaymentTermsEnum = ["NET_15", "NET_30", "NET_45", "NET_60", "NET_90", "COD", "PREPAID"]
export const PAYMENT_TERMS = [
  { value: "NET_15", label: "Net 15" },
  { value: "NET_30", label: "Net 30" },
  { value: "NET_45", label: "Net 45" },
  { value: "NET_60", label: "Net 60" },
  { value: "NET_90", label: "Net 90" },
  { value: "COD", label: "COD" },
  { value: "PREPAID", label: "Prepaid" },
] as const

export const PAYMENT_TERM_LABELS: Record<string, string> = {
  NET_15: "Net 15",
  NET_30: "Net 30",
  NET_45: "Net 45",
  NET_60: "Net 60",
  NET_90: "Net 90",
  COD: "COD",
  PREPAID: "Prepaid",
}

// ===== Lead Status =====
// Backend: LeadStatusEnum = ["NEW", "CONTACTED", "QUALIFIED", "UNQUALIFIED", "NEGOTIATING", "CONVERTED"]
export const LEAD_STATUSES = [
  { value: "NEW", label: "New" },
  { value: "CONTACTED", label: "Contacted" },
  { value: "QUALIFIED", label: "Qualified" },
  { value: "UNQUALIFIED", label: "Unqualified" },
  { value: "NEGOTIATING", label: "Negotiating" },
  { value: "CONVERTED", label: "Converted" },
] as const

export const LEAD_STATUS_COLORS: Record<string, string> = {
  NEW: "bg-blue-100 text-blue-700",
  CONTACTED: "bg-yellow-100 text-yellow-700",
  QUALIFIED: "bg-green-100 text-green-700",
  UNQUALIFIED: "bg-gray-100 text-gray-700",
  NEGOTIATING: "bg-purple-100 text-purple-700",
  CONVERTED: "bg-indigo-100 text-indigo-700",
}

export const LEAD_STATUS_LABELS: Record<string, string> = {
  NEW: "New",
  CONTACTED: "Contacted",
  QUALIFIED: "Qualified",
  UNQUALIFIED: "Unqualified",
  NEGOTIATING: "Negotiating",
  CONVERTED: "Converted",
}

// ===== Lead Source =====
// Backend: LeadSourceEnum = ["WEBSITE", "REFERRAL", "SOCIAL_MEDIA", "EVENT", "EMAIL", "COLD_CALL", "PARTNER", "OTHER"]
export const LEAD_SOURCES = [
  { value: "WEBSITE", label: "Website" },
  { value: "REFERRAL", label: "Referral" },
  { value: "SOCIAL_MEDIA", label: "Social Media" },
  { value: "EVENT", label: "Event" },
  { value: "EMAIL", label: "Email" },
  { value: "COLD_CALL", label: "Cold Call" },
  { value: "PARTNER", label: "Partner" },
  { value: "OTHER", label: "Other" },
] as const

export const LEAD_SOURCE_LABELS: Record<string, string> = {
  WEBSITE: "Website",
  REFERRAL: "Referral",
  SOCIAL_MEDIA: "Social Media",
  EVENT: "Event",
  EMAIL: "Email",
  COLD_CALL: "Cold Call",
  PARTNER: "Partner",
  OTHER: "Other",
}

// ===== Opportunity Stages =====
// Backend: OpportunityStageEnum = ["PROSPECTING", "QUALIFICATION", "NEEDS_ANALYSIS", "VALUE_PROPOSITION", "DECISION_MAKERS", "PROPOSAL", "NEGOTIATION", "CLOSED_WON", "CLOSED_LOST"]
export const OPPORTUNITY_STAGES = [
  { value: "PROSPECTING", label: "Prospecting" },
  { value: "QUALIFICATION", label: "Qualification" },
  { value: "NEEDS_ANALYSIS", label: "Needs Analysis" },
  { value: "VALUE_PROPOSITION", label: "Value Proposition" },
  { value: "DECISION_MAKERS", label: "Decision Makers" },
  { value: "PROPOSAL", label: "Proposal" },
  { value: "NEGOTIATION", label: "Negotiation" },
  { value: "CLOSED_WON", label: "Closed Won" },
  { value: "CLOSED_LOST", label: "Closed Lost" },
] as const

export const OPPORTUNITY_STAGE_COLORS: Record<string, string> = {
  PROSPECTING: "bg-gray-100 text-gray-700",
  QUALIFICATION: "bg-blue-100 text-blue-700",
  NEEDS_ANALYSIS: "bg-indigo-100 text-indigo-700",
  VALUE_PROPOSITION: "bg-purple-100 text-purple-700",
  DECISION_MAKERS: "bg-pink-100 text-pink-700",
  PROPOSAL: "bg-yellow-100 text-yellow-700",
  NEGOTIATION: "bg-orange-100 text-orange-700",
  CLOSED_WON: "bg-green-100 text-green-700",
  CLOSED_LOST: "bg-red-100 text-red-700",
}

export const OPPORTUNITY_STAGE_LABELS: Record<string, string> = {
  PROSPECTING: "Prospecting",
  QUALIFICATION: "Qualification",
  NEEDS_ANALYSIS: "Needs Analysis",
  VALUE_PROPOSITION: "Value Proposition",
  DECISION_MAKERS: "Decision Makers",
  PROPOSAL: "Proposal",
  NEGOTIATION: "Negotiation",
  CLOSED_WON: "Closed Won",
  CLOSED_LOST: "Closed Lost",
}

// ===== Communication Types =====
// Backend: CommunicationTypeEnum = ["EMAIL", "PHONE", "MEETING", "CHAT", "NOTE", "LETTER", "SMS"]
export const COMMUNICATION_TYPES = [
  { value: "EMAIL", label: "Email" },
  { value: "PHONE", label: "Phone Call" },
  { value: "MEETING", label: "Meeting" },
  { value: "CHAT", label: "Chat" },
  { value: "NOTE", label: "Note" },
  { value: "LETTER", label: "Letter" },
  { value: "SMS", label: "SMS" },
] as const

export const COMMUNICATION_TYPE_LABELS: Record<string, string> = {
  EMAIL: "Email",
  PHONE: "Phone Call",
  MEETING: "Meeting",
  CHAT: "Chat",
  NOTE: "Note",
  LETTER: "Letter",
  SMS: "SMS",
}

// ===== Communication Directions =====
// Backend: CommunicationDirectionEnum = ["INBOUND", "OUTBOUND"]
export const COMMUNICATION_DIRECTIONS = [
  { value: "INBOUND", label: "Inbound" },
  { value: "OUTBOUND", label: "Outbound" },
] as const

export const COMMUNICATION_DIRECTION_LABELS: Record<string, string> = {
  INBOUND: "Inbound",
  OUTBOUND: "Outbound",
}

// ===== Activity Types =====
// Backend: ActivityTypeEnum = ["CALL", "MEETING", "TASK", "EMAIL", "DEMO", "FOLLOWUP", "OTHER"]
export const ACTIVITY_TYPES = [
  { value: "CALL", label: "Call" },
  { value: "MEETING", label: "Meeting" },
  { value: "TASK", label: "Task" },
  { value: "EMAIL", label: "Email" },
  { value: "DEMO", label: "Demo" },
  { value: "FOLLOWUP", label: "Follow Up" },
  { value: "OTHER", label: "Other" },
] as const

export const ACTIVITY_TYPE_LABELS: Record<string, string> = {
  CALL: "Call",
  MEETING: "Meeting",
  TASK: "Task",
  EMAIL: "Email",
  DEMO: "Demo",
  FOLLOWUP: "Follow Up",
  OTHER: "Other",
}

// ===== Activity Status =====
// Backend: ActivityStatusEnum = ["PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED", "DEFERRED"]
export const ACTIVITY_STATUSES = [
  { value: "PENDING", label: "Pending" },
  { value: "IN_PROGRESS", label: "In Progress" },
  { value: "COMPLETED", label: "Completed" },
  { value: "CANCELLED", label: "Cancelled" },
  { value: "DEFERRED", label: "Deferred" },
] as const

export const ACTIVITY_STATUS_COLORS: Record<string, string> = {
  PENDING: "bg-yellow-100 text-yellow-700",
  IN_PROGRESS: "bg-blue-100 text-blue-700",
  COMPLETED: "bg-green-100 text-green-700",
  CANCELLED: "bg-gray-100 text-gray-700",
  DEFERRED: "bg-purple-100 text-purple-700",
}

export const ACTIVITY_STATUS_LABELS: Record<string, string> = {
  PENDING: "Pending",
  IN_PROGRESS: "In Progress",
  COMPLETED: "Completed",
  CANCELLED: "Cancelled",
  DEFERRED: "Deferred",
}

// ===== Priority Levels =====
// Backend: ActivityPriorityEnum = ["low", "medium", "high", "urgent"] (lowercase)
export const PRIORITY_LEVELS = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "urgent", label: "Urgent" },
] as const

export const PRIORITY_COLORS: Record<string, string> = {
  low: "bg-gray-100 text-gray-700",
  medium: "bg-blue-100 text-blue-700",
  high: "bg-yellow-100 text-yellow-700",
  urgent: "bg-red-100 text-red-700",
}

export const PRIORITY_LABELS: Record<string, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
  urgent: "Urgent",
}

// ===== Routes =====
export const CRM_ROUTES = {
  // Customer Routes
  CUSTOMERS: crmRoute("/crm/customers"),
  CUSTOMER_DETAIL: (id: string) => crmRoute(`/crm/customers/${id}`),
  CUSTOMER_CREATE: crmRoute("/crm/customers/create"),
  CUSTOMER_EDIT: (id: string) => crmRoute(`/crm/customers/${id}/edit`),

  // Supplier Routes
  SUPPLIERS: crmRoute("/crm/suppliers"),
  SUPPLIER_DETAIL: (id: string) => crmRoute(`/crm/suppliers/${id}`),
  SUPPLIER_CREATE: crmRoute("/crm/suppliers/create"),
  SUPPLIER_EDIT: (id: string) => crmRoute(`/crm/suppliers/${id}/edit`),

  // Lead Routes
  LEADS: crmRoute("/crm/leads"),
  LEAD_DETAIL: (id: string) => crmRoute(`/crm/leads/${id}`),
  LEAD_CREATE: crmRoute("/crm/leads/create"),
  LEAD_EDIT: (id: string) => crmRoute(`/crm/leads/${id}/edit`),
  LEAD_CONVERT: (id: string) => crmRoute(`/crm/leads/${id}/convert`),

  // Opportunity Routes
  OPPORTUNITIES: crmRoute("/crm/opportunities"),
  OPPORTUNITY_DETAIL: (id: string) => crmRoute(`/crm/opportunities/${id}`),
  OPPORTUNITY_CREATE: crmRoute("/crm/opportunities/create"),
  OPPORTUNITY_EDIT: (id: string) => crmRoute(`/crm/opportunities/${id}/edit`),

  // Contact Routes
  CONTACTS: crmRoute("/crm/contacts"),
  CONTACT_DETAIL: (id: string) => crmRoute(`/crm/contacts/${id}`),
  CONTACT_CREATE: crmRoute("/crm/contacts/create"),
  CONTACT_EDIT: (id: string) => crmRoute(`/crm/contacts/${id}/edit`),

  // Activity Routes
  ACTIVITIES: "/crm/activities",
  ACTIVITY_CREATE: "/crm/activities/create",

  // Note Routes
  NOTES: "/crm/notes",
  NOTE_CREATE: "/crm/notes/create",

  // Group Routes
  GROUPS: "/crm/groups",
  GROUP_CREATE: "/crm/groups/create",
  GROUP_DETAIL: (id: string) => `/crm/groups/${id}`,

  // Segment Routes
  SEGMENTS: "/crm/segments",
  SEGMENT_CREATE: "/crm/segments/create",
  SEGMENT_DETAIL: (id: string) => `/crm/segments/${id}`,

  // Pipeline
  PIPELINE: "/crm/pipeline",
}

// ============================================================================
// TanStack Query Keys
// ============================================================================

/**
 * CRM Query Keys for TanStack Query cache management
 * Structured for granular invalidation and type safety
 * 
 * Usage:
 * - List queries: crmKeys.customers.list(organizationId, filters)
 * - Detail queries: crmKeys.customers.detail(id)
 * - Invalidate all: crmKeys.customers.all
 * - Invalidate lists: crmKeys.customers.lists()
 */
export const crmKeys = {
  // Customer keys
  customers: {
    all: ["crm", "customers"] as const,
    lists: () => [...crmKeys.customers.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.customers.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.customers.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.customers.details(), id] as const,
  },

  // Supplier keys
  suppliers: {
    all: ["crm", "suppliers"] as const,
    lists: () => [...crmKeys.suppliers.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.suppliers.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.suppliers.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.suppliers.details(), id] as const,
  },

  // Contact keys
  contacts: {
    all: ["crm", "contacts"] as const,
    lists: () => [...crmKeys.contacts.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.contacts.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.contacts.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.contacts.details(), id] as const,
  },

  // Lead keys
  leads: {
    all: ["crm", "leads"] as const,
    lists: () => [...crmKeys.leads.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.leads.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.leads.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.leads.details(), id] as const,
  },

  // Opportunity keys
  opportunities: {
    all: ["crm", "opportunities"] as const,
    lists: () => [...crmKeys.opportunities.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.opportunities.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.opportunities.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.opportunities.details(), id] as const,
  },

  // Communication keys
  communications: {
    all: ["crm", "communications"] as const,
    lists: () => [...crmKeys.communications.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.communications.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.communications.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.communications.details(), id] as const,
  },

  // Activity keys
  activities: {
    all: ["crm", "activities"] as const,
    lists: () => [...crmKeys.activities.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.activities.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.activities.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.activities.details(), id] as const,
  },

  // Note keys
  notes: {
    all: ["crm", "notes"] as const,
    lists: () => [...crmKeys.notes.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.notes.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.notes.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.notes.details(), id] as const,
  },

  // Group keys
  groups: {
    all: ["crm", "groups"] as const,
    lists: () => [...crmKeys.groups.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.groups.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.groups.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.groups.details(), id] as const,
  },

  // Segment keys
  segments: {
    all: ["crm", "segments"] as const,
    lists: () => [...crmKeys.segments.all, "list"] as const,
    list: <T extends Record<string, unknown> | undefined = undefined>(
      organizationId: string,
      filters?: T
    ) => [...crmKeys.segments.lists(), organizationId, filters] as const,
    details: () => [...crmKeys.segments.all, "detail"] as const,
    detail: (id: string) => [...crmKeys.segments.details(), id] as const,
  },

  // Pipeline keys
  pipeline: {
    all: ["crm", "pipeline"] as const,
    summary: (organizationId: string) =>
      [...crmKeys.pipeline.all, "summary", organizationId] as const,
  },
} as const

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Get a label for a value from a constant array
 */
export const getLabel = <T extends { value: string; label: string }>(
  items: readonly T[],
  value: string
): string => {
  const item = items.find((i) => i.value === value)
  return item?.label ?? value
}

/**
 * Get color for a value from a color map
 */
export const getColor = (
  colorMap: Record<string, string>,
  value: string
): string => {
  return colorMap[value] ?? "bg-gray-100 text-gray-700"
}