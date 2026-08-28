/**
 * Access Module - Constants
 */

import { ScopeType, RoleType } from "./types"

export const MODULES = {
  IDENTITY: "identity",
  ORGANIZATION: "organization",
  CRM: "crm",
  SALES: "sales",
  INVENTORY: "inventory",
  FINANCE: "finance",
  AI: "ai",
  PURCHASING: "purchasing",
  BILLING: "billing",
  ACCESS: "access",
  CATALOG: "catalog",
  AUDIT: "audit",
  ANALYSIS: "analysis",
  INTEGRATION: "integration",
} as const

export type ModuleName = (typeof MODULES)[keyof typeof MODULES]

export const ACCESS_PERMISSIONS = {
  ROLE_CREATE: "access.role.create",
  ROLE_READ: "access.role.read",
  ROLE_UPDATE: "access.role.update",
  ROLE_DELETE: "access.role.delete",
  ROLE_ASSIGN: "access.role.assign",
  PERMISSION_READ: "access.permission.read",
  PERMISSION_MANAGE: "access.permission.manage",
} as const

export type AccessPermission = (typeof ACCESS_PERMISSIONS)[keyof typeof ACCESS_PERMISSIONS]

export const SCOPE_TYPE_OPTIONS = [
  { value: ScopeType.ORGANIZATION, label: "Organization" },
  { value: ScopeType.BRANCH, label: "Branch" },
  { value: ScopeType.WAREHOUSE, label: "Warehouse" },
] as const

export const ROLE_TYPE_OPTIONS = [
  { value: RoleType.SYSTEM, label: "System Role", isSystem: true },
  { value: RoleType.ORGANIZATION, label: "Organization Role", isSystem: false },
] as const

export const DEFAULT_PAGINATION = {
  limit: 20,
  offset: 0,
} as const

export const QUERY_KEYS = {
  permissions: ["permissions"] as const,
  roles: ["roles"] as const,
  assignments: ["assignments"] as const,
}

export function getScopeTypeLabel(scopeType: ScopeType): string {
  const labels: Record<ScopeType, string> = {
    [ScopeType.ORGANIZATION]: "Organization",
    [ScopeType.BRANCH]: "Branch",
    [ScopeType.WAREHOUSE]: "Warehouse",
  }
  return labels[scopeType] || scopeType
}