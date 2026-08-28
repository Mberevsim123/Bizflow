import { create } from "zustand"
import { persist } from "zustand/middleware"
import type { Organization } from "@/features/organization/types"
import { updateOrganizationContext } from "@/lib/api-client"

export interface OrganizationState {
  organizations: Organization[]
  currentOrganization: Organization | null
  isLoading: boolean
  isFirstTimeUser: boolean
  setOrganizations: (organizations: Organization[]) => void
  setCurrentOrganization: (organization: Organization | null) => void
  setFirstTimeUser: (isFirstTimeUser: boolean) => void
  addOrganization: (organization: Organization) => void
  updateOrganization: (id: string, data: Partial<Organization>) => void
  removeOrganization: (id: string) => void
  setLoading: (isLoading: boolean) => void
  hasOrganizationAccess: (orgId: string) => boolean
  getOrganizationById: (orgId: string) => Organization | undefined
}

export const useOrganizationStore = create<OrganizationState>()(
  persist(
    (set, get) => ({
      organizations: [],
      currentOrganization: null,
      isLoading: false,
      isFirstTimeUser: false,

      setOrganizations: (organizations) => {
        const currentOrg = get().currentOrganization
        const isCurrentStillValid =
          currentOrg && organizations.some((org) => org.id === currentOrg.id)
        const newCurrent = isCurrentStillValid
          ? currentOrg
          : organizations.length > 0
          ? organizations[0]
          : null

        updateOrganizationContext(newCurrent?.id || null)

        set({
          organizations,
          currentOrganization: newCurrent,
          isLoading: false,
          isFirstTimeUser: organizations.length === 0,
        })
      },

      setCurrentOrganization: (organization) => {
        if (!organization) {
          updateOrganizationContext(null)
          set({ currentOrganization: null })
          return
        }

        const state = get()
        const exists = state.organizations.some((org) => org.id === organization.id)
        const updatedOrganizations = exists
          ? state.organizations.map((org) =>
              org.id === organization.id ? { ...org, ...organization } : org
            )
          : [...state.organizations, organization]

        updateOrganizationContext(organization.id)
        set({
          organizations: updatedOrganizations,
          currentOrganization: organization,
          isFirstTimeUser: false,
        })
      },

      setFirstTimeUser: (isFirstTimeUser) => set({ isFirstTimeUser }),

      addOrganization: (organization) => {
        if (!organization?.id) return

        const state = get()
        const exists = state.organizations.some((org) => org.id === organization.id)
        const updatedOrganizations = exists
          ? state.organizations.map((org) =>
              org.id === organization.id ? { ...org, ...organization } : org
            )
          : [...state.organizations, organization]

        const shouldSetAsCurrent = !state.currentOrganization || !exists
        const newCurrent = shouldSetAsCurrent ? organization : state.currentOrganization

        if (shouldSetAsCurrent) {
          updateOrganizationContext(organization.id)
        }

        set({
          organizations: updatedOrganizations,
          currentOrganization: newCurrent,
          isFirstTimeUser: false,
        })
      },

      updateOrganization: (id, data) =>
        set((state) => {
          const updated = state.organizations.map((org) =>
            org.id === id ? { ...org, ...data } : org
          )
          const isCurrentTarget = state.currentOrganization?.id === id
          const current = isCurrentTarget
            ? { ...state.currentOrganization, ...data }
            : state.currentOrganization

          if (isCurrentTarget && current?.id) {
            updateOrganizationContext(current.id)
          }

          return {
            organizations: updated,
            currentOrganization: current as Organization | null,
          }
        }),

      removeOrganization: (id) =>
        set((state) => {
          const remainingOrgs = state.organizations.filter((org) => org.id !== id)
          const newCurrent =
            state.currentOrganization?.id === id
              ? remainingOrgs.length > 0
                ? remainingOrgs[0]
                : null
              : state.currentOrganization

          if (state.currentOrganization?.id === id) {
            updateOrganizationContext(newCurrent?.id || null)
          }

          return {
            organizations: remainingOrgs,
            currentOrganization: newCurrent,
            isFirstTimeUser: remainingOrgs.length === 0,
          }
        }),

      setLoading: (isLoading) => set({ isLoading }),

      hasOrganizationAccess: (orgId: string) => {
        const state = get()
        return state.organizations.some((org) => org.id === orgId)
      },

      getOrganizationById: (orgId: string) => {
        const state = get()
        return state.organizations.find((org) => org.id === orgId)
      },
    }),
    {
      name: "organization-storage",
      partialize: (state) => ({
        currentOrganization: state.currentOrganization,
        organizations: state.organizations,
        isFirstTimeUser: state.isFirstTimeUser,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          state.setLoading(false)
          if (state.currentOrganization?.id) {
            updateOrganizationContext(state.currentOrganization.id)
          }
        }
      },
    }
  )
)