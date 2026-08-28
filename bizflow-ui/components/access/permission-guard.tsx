"use client"

import { ReactNode } from "react"
import { useAuthStore } from "@/stores"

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
  const hasPermission = useAuthStore((state) => state.hasPermission)
  const isLoading = useAuthStore((state) => state.isLoading)

  // Guard against checking permissions before store rehydrates or authenticates
  if (isLoading) {
    return null
  }

  const permissionsToCheck = Array.isArray(permission) ? permission : [permission]

  const hasAccess = requireAll
    ? permissionsToCheck.every((perm) => hasPermission(perm))
    : permissionsToCheck.some((perm) => hasPermission(perm))

  if (!hasAccess) {
    return <>{fallback}</>
  }

  // Avoid wrapping children in a wrapper div to preserve layout/flex parent structures
  return <>{children}</>
}