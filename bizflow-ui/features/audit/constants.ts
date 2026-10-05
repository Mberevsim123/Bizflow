import type { Route } from "next"
import type { AuditAction, AuditEntityType } from "./types"

const auditRoute = (path: string) => path as Route

export const AUDIT_ROUTES = {
  LOGS: auditRoute("/audit"),
} as const

export const AUDIT_PERMISSIONS = {
  LOG_READ: "audit.log.read",
  LOG_EXPORT: "audit.log.export",
} as const

export const AUDIT_ACTIONS: { value: AuditAction; label: string }[] = [
  { value: "create", label: "Create" },
  { value: "read", label: "Read" },
  { value: "update", label: "Update" },
  { value: "delete", label: "Delete" },
  { value: "login", label: "Login" },
  { value: "logout", label: "Logout" },
  { value: "export", label: "Export" },
  { value: "import", label: "Import" },
  { value: "approve", label: "Approve" },
  { value: "reject", label: "Reject" },
  { value: "post", label: "Post" },
  { value: "cancel", label: "Cancel" },
  { value: "send", label: "Send" },
  { value: "receive", label: "Receive" },
  { value: "pay", label: "Pay" },
  { value: "refund", label: "Refund" },
  { value: "system", label: "System" },
  { value: "other", label: "Other" },
]

export const AUDIT_ENTITY_TYPES: { value: AuditEntityType; label: string }[] = [
  { value: "user", label: "User" },
  { value: "organization", label: "Organization" },
  { value: "customer", label: "Customer" },
  { value: "supplier", label: "Supplier" },
  { value: "product", label: "Product" },
  { value: "category", label: "Category" },
  { value: "inventory", label: "Inventory" },
  { value: "sales_order", label: "Sales Order" },
  { value: "purchase_order", label: "Purchase Order" },
  { value: "invoice", label: "Invoice" },
  { value: "payment", label: "Payment" },
  { value: "quotation", label: "Quotation" },
  { value: "receipt", label: "Receipt" },
  { value: "account", label: "Account" },
  { value: "journal_entry", label: "Journal Entry" },
  { value: "role", label: "Role" },
  { value: "permission", label: "Permission" },
  { value: "system", label: "System" },
  { value: "security_event", label: "Security Event" },
  { value: "audit_log", label: "Audit Log" },
  { value: "other", label: "Other" },
]

export const auditKeys = {
  all: ["audit"] as const,
  tenant: (organizationId: string | null | undefined) => [...auditKeys.all, organizationId || "no-org"] as const,
  logs: (organizationId: string | null | undefined, filters?: object) => [...auditKeys.tenant(organizationId), "logs", filters || {}] as const,
  detail: (organizationId: string | null | undefined, id: string) => [...auditKeys.tenant(organizationId), "detail", id] as const,
}

export const AUDIT_ACTION_TONES: Record<string, "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info"> = {
  create: "success",
  update: "info",
  delete: "destructive",
  login: "secondary",
  logout: "outline",
  export: "warning",
  approve: "success",
  reject: "destructive",
  system: "secondary",
}
