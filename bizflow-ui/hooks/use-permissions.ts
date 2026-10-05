import { useEffect, useMemo } from "react"
import { useAuthStore } from "@/stores"
import { useOrganizationStore } from "@/stores"
import { usePermissionStore } from "@/stores/permission.store"
import { useUserPermissions } from "@/features/access/hooks"

const OWNER_MARKER_PERMISSIONS = ["organization.tenant.manage", "org.organization.delete"]

export function useLoadUserPermissions() {
  const { user, isAuthenticated } = useAuthStore()
  const organizationId = useOrganizationStore((state) => state.currentOrganization?.id ?? null)
  const { setUserPermissions, setLoading, isLoading } = usePermissionStore()

  // Called with a single string | null parameter matching useUserPermissions signature
  const { data: permissions, error, isLoading: permissionsLoading } = useUserPermissions(
    user?.id || null
  )

  useEffect(() => {
    if (!isAuthenticated || !organizationId) {
      setUserPermissions([])
      setLoading(false)
      return
    }

    if (permissionsLoading) {
      setUserPermissions([])
      setLoading(true)
    } else if (permissions) {
      // permissions is already string[], pass directly to store
      setUserPermissions(permissions)
      setLoading(false)
    } else if (error) {
      setUserPermissions([])
      setLoading(false)
    }
  }, [
    error,
    isAuthenticated,
    organizationId,
    permissions,
    permissionsLoading,
    setLoading,
    setUserPermissions,
  ])

  return { isLoading: isLoading || permissionsLoading }
}

export function usePermissions() {
  const {
    hasPermission: hasStoredPermission,
    hasAnyPermission: hasAnyStoredPermission,
    hasAllPermissions: hasAllStoredPermissions,
  } = usePermissionStore()
  const {
    user,
    hasPermission: hasAuthPermission,
    hasAnyPermission: hasAnyAuthPermission,
    hasAllPermissions: hasAllAuthPermissions,
  } = useAuthStore()

  return useMemo(() => {
    const hasOwnerAuthority = () =>
      OWNER_MARKER_PERMISSIONS.some(
        (permission) => hasAuthPermission(permission) || hasStoredPermission(permission)
      )

    const canFn = (permission: string) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return hasAuthPermission(permission) || hasStoredPermission(permission) || hasOwnerAuthority()
    }

    const canAnyFn = (permissions: string[]) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return permissions.some(canFn) || hasAnyAuthPermission(permissions) || hasAnyStoredPermission(permissions)
    }

    const canAllFn = (permissions: string[]) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return permissions.every(canFn) || hasAllAuthPermissions(permissions) || hasAllStoredPermissions(permissions)
    }

    return {
      can: canFn,
      hasPermission: canFn, // Alias for backward compatibility
      canAny: canAnyFn,
      hasAnyPermission: canAnyFn,
      canAll: canAllFn,
      hasAllPermissions: canAllFn,
    }
  }, [
    hasAuthPermission,
    hasAnyAuthPermission,
    hasAllAuthPermissions,
    hasStoredPermission,
    hasAnyStoredPermission,
    hasAllStoredPermissions,
    user?.is_superuser,
  ])
}

export function useModulePermissions(module: string) {
  const { getPermissionsByModule, availablePermissions } = usePermissionStore()

  return useMemo(
    () => ({
      permissions: getPermissionsByModule(module),
      allPermissions: availablePermissions,
    }),
    [module, getPermissionsByModule, availablePermissions]
  )
}

export function useResourcePermissions(module: string, resource: string) {
  const { getPermissionsByResource } = usePermissionStore()

  return useMemo(
    () => ({
      permissions: getPermissionsByResource(module, resource),
    }),
    [module, resource, getPermissionsByResource]
  )
}
