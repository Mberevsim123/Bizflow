import { create } from "zustand"
import { persist } from "zustand/middleware"
import type { User } from "@/features/identity/types"
import { clearAuth } from "@/lib/api-client"

type PersistedAuthState = Partial<AuthState> & {
  permissions?: string[] | Set<string>
}

export interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  permissions: Set<string>
  loginMethod: string | null
  setUser: (user: User | null, permissions?: string[]) => void
  setAuthenticated: (value: boolean) => void
  setLoading: (value: boolean) => void
  setPermissions: (permissions: string[]) => void
  hasPermission: (permission: string) => boolean
  hasAnyPermission: (permissions: string[]) => boolean
  hasAllPermissions: (permissions: string[]) => boolean
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      permissions: new Set<string>(),
      loginMethod: null,

      setUser: (user, permissions = []) => {
        set({
          user,
          isAuthenticated: !!user,
          isLoading: false,
          permissions: new Set(permissions),
        })
      },

      setAuthenticated: (isAuthenticated) => set({ isAuthenticated }),

      setLoading: (isLoading) => set({ isLoading }),

      setPermissions: (permissions) => {
        set({ permissions: new Set(permissions) })
      },

      hasPermission: (permission: string) => {
        const state = get()
        if (process.env.NODE_ENV === "development" && state.user?.is_superuser) {
          return true
        }
        return state.permissions.has(permission)
      },

      hasAnyPermission: (permissions: string[]) => {
        const state = get()
        if (process.env.NODE_ENV === "development" && state.user?.is_superuser) {
          return true
        }
        return permissions.some((p) => state.permissions.has(p))
      },

      hasAllPermissions: (permissions: string[]) => {
        const state = get()
        if (process.env.NODE_ENV === "development" && state.user?.is_superuser) {
          return true
        }
        return permissions.every((p) => state.permissions.has(p))
      },

      logout: () => {
        clearAuth()
        set({
          user: null,
          isAuthenticated: false,
          isLoading: false,
          permissions: new Set(),
          loginMethod: null,
        })
      },
    }),
    {
      name: "auth-storage",
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
        permissions: Array.from(state.permissions),
        loginMethod: state.loginMethod,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          const partialState = state as PersistedAuthState
          if (Array.isArray(partialState.permissions)) {
            state.permissions = new Set(partialState.permissions)
          }
          state.setLoading(false)
        }
      },
    }
  )
)
