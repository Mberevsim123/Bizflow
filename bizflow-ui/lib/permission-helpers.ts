/**
 * Access Module - Permission Helpers
 */

import type { Permission, Role, RoleDetail } from "@/features/access/types"

export function getRolePermissionCodes(role: Role): string[] {
  return (role as Partial<RoleDetail>).permissions?.map((p: Permission) => p.code) || []
}

export function isSystemRole(role: Role): boolean {
  return role.role_type === "system" || role.is_managed
}

export function canModifyRole(role: Role): boolean {
  return !isSystemRole(role) && role.organization_id !== null
}

export function canDeleteRole(role: Role): boolean {
  return canModifyRole(role) && !role.is_managed
}

export function groupPermissionsByModule(permissions: Permission[]): Record<string, Permission[]> {
  const grouped: Record<string, Permission[]> = {}
  for (const permission of permissions) {
    if (!grouped[permission.module]) {
      grouped[permission.module] = []
    }
    grouped[permission.module].push(permission)
  }
  return grouped
}

export function getScopeTypeLabel(scopeType: string): string {
  const labels: Record<string, string> = {
    organization: "Organization",
    branch: "Branch",
    warehouse: "Warehouse",
  }
  return labels[scopeType] || scopeType
}
