// Customer Types
export const CUSTOMER_TYPES = [
  { value: "business", label: "Business" },
  { value: "individual", label: "Individual" },
  { value: "non_profit", label: "Non-Profit" },
  { value: "government", label: "Government" },
] as const

export const CUSTOMER_STATUSES = [
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
  { value: "lead", label: "Lead" },
  { value: "prospect", label: "Prospect" },
  { value: "churned", label: "Churned" },
] as const

export const CUSTOMER_STATUS_COLORS: Record<string, string> = {
  active: "bg-green-100 text-green-700",
  inactive: "bg-gray-100 text-gray-700",
  lead: "bg-blue-100 text-blue-700",
  prospect: "bg-yellow-100 text-yellow-700",
  churned: "bg-red-100 text-red-700",
}

// Lead Types
export const LEAD_STATUSES = [
  { value: "new", label: "New" },
  { value: "contacted", label: "Contacted" },
  { value: "qualified", label: "Qualified" },
  { value: "unqualified", label: "Unqualified" },
  { value: "converted", label: "Converted" },
  { value: "lost", label: "Lost" },
] as const

export const LEAD_STATUS_COLORS: Record<string, string> = {
  new: "bg-blue-100 text-blue-700",
  contacted: "bg-yellow-100 text-yellow-700",
  qualified: "bg-green-100 text-green-700",
  unqualified: "bg-gray-100 text-gray-700",
  converted: "bg-purple-100 text-purple-700",
  lost: "bg-red-100 text-red-700",
}

export const LEAD_SOURCES = [
  { value: "website", label: "Website" },
  { value: "referral", label: "Referral" },
  { value: "social_media", label: "Social Media" },
  { value: "email_campaign", label: "Email Campaign" },
  { value: "event", label: "Event" },
  { value: "cold_call", label: "Cold Call" },
  { value: "advertisement", label: "Advertisement" },
  { value: "partner", label: "Partner" },
  { value: "other", label: "Other" },
] as const

// Opportunity Types
export const OPPORTUNITY_STAGES = [
  { value: "prospecting", label: "Prospecting" },
  { value: "qualification", label: "Qualification" },
  { value: "needs_analysis", label: "Needs Analysis" },
  { value: "value_proposition", label: "Value Proposition" },
  { value: "decision_maker", label: "Decision Maker" },
  { value: "proposal", label: "Proposal" },
  { value: "negotiation", label: "Negotiation" },
  { value: "closing", label: "Closing" },
  { value: "closed_won", label: "Closed Won" },
  { value: "closed_lost", label: "Closed Lost" },
] as const

export const OPPORTUNITY_STAGE_COLORS: Record<string, string> = {
  prospecting: "bg-gray-100 text-gray-700",
  qualification: "bg-blue-100 text-blue-700",
  needs_analysis: "bg-indigo-100 text-indigo-700",
  value_proposition: "bg-purple-100 text-purple-700",
  decision_maker: "bg-pink-100 text-pink-700",
  proposal: "bg-yellow-100 text-yellow-700",
  negotiation: "bg-orange-100 text-orange-700",
  closing: "bg-red-100 text-red-700",
  closed_won: "bg-green-100 text-green-700",
  closed_lost: "bg-gray-100 text-gray-700",
}

// Activity Types
export const ACTIVITY_TYPES = [
  { value: "call", label: "Call" },
  { value: "email", label: "Email" },
  { value: "meeting", label: "Meeting" },
  { value: "task", label: "Task" },
  { value: "reminder", label: "Reminder" },
  { value: "follow_up", label: "Follow Up" },
  { value: "demo", label: "Demo" },
  { value: "presentation", label: "Presentation" },
  { value: "review", label: "Review" },
  { value: "other", label: "Other" },
] as const

export const ACTIVITY_STATUSES = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
  { value: "deferred", label: "Deferred" },
] as const

export const ACTIVITY_STATUS_COLORS: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-700",
  in_progress: "bg-blue-100 text-blue-700",
  completed: "bg-green-100 text-green-700",
  cancelled: "bg-gray-100 text-gray-700",
  deferred: "bg-purple-100 text-purple-700",
}

// Priority Levels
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

// Communication Types
export const COMMUNICATION_TYPES = [
  { value: "email", label: "Email" },
  { value: "phone_call", label: "Phone Call" },
  { value: "meeting", label: "Meeting" },
  { value: "sms", label: "SMS" },
  { value: "letter", label: "Letter" },
  { value: "note", label: "Note" },
  { value: "task", label: "Task" },
  { value: "other", label: "Other" },
] as const

export const COMMUNICATION_DIRECTIONS = [
  { value: "inbound", label: "Inbound" },
  { value: "outbound", label: "Outbound" },
] as const

// Payment Terms
export const PAYMENT_TERMS = [
  { value: "net_15", label: "Net 15" },
  { value: "net_30", label: "Net 30" },
  { value: "net_45", label: "Net 45" },
  { value: "net_60", label: "Net 60" },
  { value: "due_on_receipt", label: "Due on Receipt" },
  { value: "cod", label: "COD" },
  { value: "prepaid", label: "Prepaid" },
  { value: "letter_of_credit", label: "Letter of Credit" },
] as const

// Routes
export const CRM_ROUTES = {
  LIST: "/crm",
  CUSTOMERS: "/crm/customers",
  CUSTOMER_DETAIL: (id: string) => `/crm/customers/${id}`,
  CUSTOMER_CREATE: "/crm/customers/create",
  SUPPLIERS: "/crm/suppliers",
  SUPPLIER_DETAIL: (id: string) => `/crm/suppliers/${id}`,
  SUPPLIER_CREATE: "/crm/suppliers/create",
  LEADS: "/crm/leads",
  LEAD_DETAIL: (id: string) => `/crm/leads/${id}`,
  LEAD_CREATE: "/crm/leads/create",
  OPPORTUNITIES: "/crm/opportunities",
  OPPORTUNITY_DETAIL: (id: string) => `/crm/opportunities/${id}`,
  OPPORTUNITY_CREATE: "/crm/opportunities/create",
  GROUPS: "/crm/groups",
}