import { useEffect, useMemo } from "react"
import { useAuthStore } from "@/stores"
import { usePermissionStore } from "@/stores/permission.store"
import { useUserPermissions } from "@/features/access/hooks"

export function useLoadUserPermissions() {
  const { user, isAuthenticated } = useAuthStore()
  const { setUserPermissions, setLoading, isLoading } = usePermissionStore()

  // Called with a single string | null parameter matching useUserPermissions signature
  const { data: permissions, isLoading: permissionsLoading } = useUserPermissions(
    user?.id || null
  )

  useEffect(() => {
    if (permissionsLoading) {
      setLoading(true)
    } else if (permissions) {
      // permissions is already string[], pass directly to store
      setUserPermissions(permissions)
      setLoading(false)
    } else if (!isAuthenticated) {
      setUserPermissions([])
      setLoading(false)
    }
  }, [permissions, permissionsLoading, setUserPermissions, setLoading, isAuthenticated])

  return { isLoading: isLoading || permissionsLoading }
}

export function usePermissions() {
  const { hasPermission, hasAnyPermission, hasAllPermissions } = usePermissionStore()
  const { user } = useAuthStore()

  return useMemo(() => {
    const canFn = (permission: string) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return hasPermission(permission)
    }

    const canAnyFn = (permissions: string[]) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return hasAnyPermission(permissions)
    }

    const canAllFn = (permissions: string[]) => {
      if (process.env.NODE_ENV === "development" && user?.is_superuser) {
        return true
      }
      return hasAllPermissions(permissions)
    }

    return {
      can: canFn,
      hasPermission: canFn, // Alias for backward compatibility
      canAny: canAnyFn,
      hasAnyPermission: canAnyFn,
      canAll: canAllFn,
      hasAllPermissions: canAllFn,
    }
  }, [hasPermission, hasAnyPermission, hasAllPermissions, user?.is_superuser])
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