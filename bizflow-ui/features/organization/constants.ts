import type { Route } from "next"

export const ORGANIZATION_STATUSES = [
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
  { value: "suspended", label: "Suspended" },
  { value: "trial", label: "Trial" },
  { value: "cancelled", label: "Cancelled" },
] as const

// NOT exhaustive. Roles are defined per-organization via the Access module.
// This list is a starting-point suggestion set for a role picker's default options,
// not a validation source.
export const MEMBERSHIP_ROLES = [
  { value: "owner", label: "Owner" },
  { value: "admin", label: "Admin" },
  { value: "manager", label: "Manager" },
  { value: "member", label: "Member" },
  { value: "viewer", label: "Viewer" },
] as const

export const WAREHOUSE_TYPES = [
  { value: "physical", label: "Physical" },
  { value: "virtual", label: "Virtual" },
  { value: "drop-ship", label: "Drop Ship" },
] as const

export const ORGANIZATION_ROUTES = {
  LIST: "/organization" as Route,
  DETAIL: (id: string) => `/organization/${id}` as Route,
  EDIT: (id: string) => `/organization/${id}/edit` as Route,
  CREATE: "/organization/create" as Route,
  BRANCHES: (id?: string) => (id ? `/organization/${id}/branches` as Route : "/organization/branches" as Route),
  WAREHOUSES: (id?: string) => (id ? `/organization/${id}/warehouses` as Route : "/organization/warehouses" as Route),
  MEMBERS: (id?: string) => (id ? `/organization/${id}/members` as Route : "/organization/members" as Route),
  STATIC_BRANCHES: "/organization/branches" as Route,
  STATIC_WAREHOUSES: "/organization/warehouses" as Route,
  STATIC_MEMBERS: "/organization/members" as Route,
}

export const ORGANIZATION_LIMITS = {
  MAX_NAME_LENGTH: 255,
  MAX_SLUG_LENGTH: 100,
  MAX_DESCRIPTION_LENGTH: 1000,
  MAX_BRANCH_CODE_LENGTH: 20,
  MAX_WAREHOUSE_CODE_LENGTH: 20,
} as const

// Query Keys
export const orgKeys = {
  all: ["organizations"] as const,
  lists: () => [...orgKeys.all, "list"] as const,
  list: (page: number, pageSize: number) => [...orgKeys.lists(), page, pageSize] as const,
  details: () => [...orgKeys.all, "detail"] as const,
  detail: (id: string) => [...orgKeys.details(), id] as const,
  branches: (orgId: string) => [...orgKeys.detail(orgId), "branches"] as const,
  warehouses: (orgId: string) => [...orgKeys.detail(orgId), "warehouses"] as const,
  members: (orgId: string) => [...orgKeys.detail(orgId), "members"] as const,
}