"use client"

import { ReactNode } from "react"
import { useAuthStore } from "@/stores"
import { usePermissionStore } from "@/stores/permission.store"

const OWNER_MARKER_PERMISSIONS = ["organization.tenant.manage", "org.organization.delete"]

interface PermissionGuardProps {
  children: ReactNode
  permission: string | string[]
  fallback?: ReactNode
  className?: string
  /**
   * Requires ALL specified permissions if array is provided.
   * Defaults to false (requires ANY permission in array).
   */
  requireAll?: boolean
}

export function PermissionGuard({
  children,
  permission,
  fallback = null,
  requireAll = false,
}: PermissionGuardProps) {
  const authHasPermission = useAuthStore((state) => state.hasPermission)
  const isAuthLoading = useAuthStore((state) => state.isLoading)
  const storedHasPermission = usePermissionStore((state) => state.hasPermission)
  const isPermissionLoading = usePermissionStore((state) => state.isLoading)

  // Guard against checking permissions before store rehydrates or authenticates
  if (isAuthLoading || isPermissionLoading) {
    return null
  }

  const permissionsToCheck = Array.isArray(permission) ? permission : [permission]
  const hasOwnerAuthority = OWNER_MARKER_PERMISSIONS.some(
    (perm) => authHasPermission(perm) || storedHasPermission(perm)
  )
  const hasEffectivePermission = (perm: string) =>
    authHasPermission(perm) ||
    storedHasPermission(perm) ||
    hasOwnerAuthority

  const hasAccess = requireAll
    ? permissionsToCheck.every(hasEffectivePermission)
    : permissionsToCheck.some(hasEffectivePermission)

  if (!hasAccess) {
    return <>{fallback}</>
  }

  // Avoid wrapping children in a wrapper div to preserve layout/flex parent structures
  return <>{children}</>
}
