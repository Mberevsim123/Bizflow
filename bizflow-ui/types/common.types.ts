// ===== Common Types =====
export type ID = string
export type Status = "idle" | "loading" | "success" | "error"
export type SortDirection = "asc" | "desc"
export type Theme = "light" | "dark" | "system"

// ===== Sort & Filter =====
export interface SortConfig {
  field: string
  direction: SortDirection
}

export interface FilterConfig {
  field: string
  operator: "eq" | "neq" | "gt" | "gte" | "lt" | "lte" | "contains" | "startsWith" | "endsWith"
  value: unknown
}

export interface Option {
  label: string
  value: string
}

export interface BreadcrumbItem {
  label: string
  href: string
  active?: boolean
}

// ===== Table =====
export interface Column<T> {
  key: keyof T | string
  header: string
  accessor?: (row: T) => React.ReactNode
  sortable?: boolean
  filterable?: boolean
  width?: string | number
  align?: "left" | "center" | "right"
}

// ===== Form =====
export interface FormFieldError {
  field: string
  message: string
}

export interface FormState<T> {
  values: T
  errors: FormFieldError[]
  isSubmitting: boolean
  isDirty: boolean
  isValid: boolean
}

// ===== Notification =====
export interface Notification {
  id: string
  type: "info" | "success" | "warning" | "error"
  title: string
  message?: string
  read: boolean
  created_at: string
  link?: string
  action?: {
    label: string
    onClick: () => void
  }
}