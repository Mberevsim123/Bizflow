import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"

export type AuditAction =
  | "create"
  | "read"
  | "update"
  | "delete"
  | "login"
  | "logout"
  | "export"
  | "import"
  | "approve"
  | "reject"
  | "post"
  | "cancel"
  | "send"
  | "receive"
  | "pay"
  | "refund"
  | "system"
  | "other"

export type AuditEntityType =
  | "user"
  | "organization"
  | "customer"
  | "supplier"
  | "product"
  | "category"
  | "inventory"
  | "sales_order"
  | "purchase_order"
  | "invoice"
  | "payment"
  | "quotation"
  | "receipt"
  | "account"
  | "journal_entry"
  | "role"
  | "permission"
  | "system"
  | "security_event"
  | "audit_log"
  | "other"

export interface AuditChange {
  id: string
  audit_log_id: string
  field_name: string
  old_value: string | null
  new_value: string | null
  created_at: string
}

export interface AuditLog {
  id: string
  organization_id: string | null
  user_id: string | null
  action: AuditAction
  entity_type: AuditEntityType
  entity_id: string | null
  changes: Record<string, unknown>[] | null
  ip_address: string | null
  user_agent: string | null
  timestamp: string
  metadata?: Record<string, unknown> | null
  created_at: string
  user_name?: string | null
  user_email?: string | null
}

export interface AuditLogDetail extends AuditLog {
  change_records: AuditChange[]
}

export interface AuditLogFilters extends PaginationParams {
  action?: AuditAction | "all"
  entity_type?: AuditEntityType | "all"
  entity_id?: string
  target_user_id?: string
  start_date?: string
  end_date?: string
}

export type AuditLogPage = PaginatedResponse<AuditLog>

export interface AuditExport {
  items: AuditLog[]
  total: number
  exported: number
}
