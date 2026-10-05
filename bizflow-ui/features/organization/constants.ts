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
  BRANCHES: (id: string) => `/organization/${id}/branches` as Route,
  WAREHOUSES: (id: string) => `/organization/${id}/warehouses` as Route,
  MEMBERS: (id: string) => `/organization/${id}/members` as Route,
  ROLES: (id: string) => `/organization/${id}/roles` as Route,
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
  list: (activeOrgId: string | null, page: number, pageSize: number) =>
    [...orgKeys.lists(), activeOrgId ?? "no-active-organization", page, pageSize] as const,
  details: () => [...orgKeys.all, "detail"] as const,
  detail: (id: string) => [...orgKeys.details(), id] as const,
  branchesPrefix: (orgId: string) => [...orgKeys.detail(orgId), "branches"] as const,
  branches: (orgId: string, page: number = 1, pageSize: number = 20, includeInactive: boolean = false) =>
    [...orgKeys.branchesPrefix(orgId), page, pageSize, includeInactive] as const,
  warehousesPrefix: (orgId: string) => [...orgKeys.detail(orgId), "warehouses"] as const,
  warehouses: (orgId: string, page: number = 1, pageSize: number = 20, includeInactive: boolean = false) =>
    [...orgKeys.warehousesPrefix(orgId), page, pageSize, includeInactive] as const,
  membersPrefix: (orgId: string) => [...orgKeys.detail(orgId), "members"] as const,
  members: (orgId: string, page: number = 1, pageSize: number = 20, includeInactive: boolean = false) =>
    [...orgKeys.membersPrefix(orgId), page, pageSize, includeInactive] as const,
}
