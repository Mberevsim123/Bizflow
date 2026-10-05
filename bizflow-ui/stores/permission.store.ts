import { create } from "zustand"
import { persist } from "zustand/middleware"

export interface Permission {
  id: string
  code: string
  module: string
  resource: string
  action: string
  description: string | null
  is_managed: boolean
}

export interface PermissionState {
  availablePermissions: Permission[]
  userPermissions: Set<string>
  isLoading: boolean
  setAvailablePermissions: (permissions: Permission[]) => void
  setUserPermissions: (permissionCodes: string[]) => void
  addUserPermissions: (permissionCodes: string[]) => void
  clearUserPermissions: () => void
  hasPermission: (permissionCode: string) => boolean
  hasAnyPermission: (permissionCodes: string[]) => boolean
  hasAllPermissions: (permissionCodes: string[]) => boolean
  getPermissionsByModule: (module: string) => Permission[]
  getPermissionsByResource: (module: string, resource: string) => Permission[]
  setLoading: (isLoading: boolean) => void
}

type PersistedPermissionState = PermissionState & {
  userPermissions?: string[] | Set<string>
}

function arePermissionSetsEqual(current: Set<string>, next: Set<string>) {
  if (current.size !== next.size) return false

  for (const permission of current) {
    if (!next.has(permission)) return false
  }

  return true
}

export const usePermissionStore = create<PermissionState>()(
  persist(
    (set, get) => ({
      availablePermissions: [],
      userPermissions: new Set<string>(),
      isLoading: false,

      setAvailablePermissions: (permissions) =>
        set({ availablePermissions: permissions }),

      setUserPermissions: (permissionCodes) =>
        set((state) => {
          const nextPermissions = new Set(permissionCodes)

          if (arePermissionSetsEqual(state.userPermissions, nextPermissions)) {
            return state
          }

          return { userPermissions: nextPermissions }
        }),

      addUserPermissions: (permissionCodes) =>
        set((state) => {
          const newSet = new Set(state.userPermissions)
          permissionCodes.forEach((code) => newSet.add(code))
          return { userPermissions: newSet }
        }),

      clearUserPermissions: () =>
        set((state) => {
          if (state.userPermissions.size === 0) {
            return state
          }

          return { userPermissions: new Set<string>() }
        }),

      hasPermission: (permissionCode: string) => {
        const state = get()
        return state.userPermissions.has(permissionCode)
      },

      hasAnyPermission: (permissionCodes: string[]) => {
        const state = get()
        return permissionCodes.some((code) => state.userPermissions.has(code))
      },

      hasAllPermissions: (permissionCodes: string[]) => {
        const state = get()
        return permissionCodes.every((code) => state.userPermissions.has(code))
      },

      getPermissionsByModule: (module: string) => {
        const state = get()
        return state.availablePermissions.filter((p) => p.module === module)
      },

      getPermissionsByResource: (module: string, resource: string) => {
        const state = get()
        return state.availablePermissions.filter(
          (p) => p.module === module && p.resource === resource
        )
      },

      setLoading: (isLoading) =>
        set((state) => {
          if (state.isLoading === isLoading) {
            return state
          }

          return { isLoading }
        }),
    }),
    {
      name: "permission-storage",
      partialize: (state) => ({
        userPermissions: Array.from(state.userPermissions),
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          const partialState = state as PersistedPermissionState
          if (Array.isArray(partialState.userPermissions)) {
            state.userPermissions = new Set(partialState.userPermissions)
          }
          state.setLoading(false)
        }
      },
    }
  )
)
