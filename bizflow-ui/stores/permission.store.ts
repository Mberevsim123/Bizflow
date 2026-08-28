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

export const usePermissionStore = create<PermissionState>()(
  persist(
    (set, get) => ({
      availablePermissions: [],
      userPermissions: new Set<string>(),
      isLoading: false,

      setAvailablePermissions: (permissions) =>
        set({ availablePermissions: permissions }),

      setUserPermissions: (permissionCodes) =>
        set({ userPermissions: new Set(permissionCodes) }),

      addUserPermissions: (permissionCodes) =>
        set((state) => {
          const newSet = new Set(state.userPermissions)
          permissionCodes.forEach((code) => newSet.add(code))
          return { userPermissions: newSet }
        }),

      clearUserPermissions: () =>
        set({ userPermissions: new Set<string>() }),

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

      setLoading: (isLoading) => set({ isLoading }),
    }),
    {
      name: "permission-storage",
      partialize: (state) => ({
        userPermissions: Array.from(state.userPermissions),
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          const partialState = state as any
          if (Array.isArray(partialState.userPermissions)) {
            state.userPermissions = new Set(partialState.userPermissions)
          }
          state.setLoading(false)
        }
      },
    }
  )
)