import { create } from "zustand"
import { persist } from "zustand/middleware"

interface AppState {
  sidebarOpen: boolean
  isMobile: boolean
  toggleSidebar: () => void
  setSidebarOpen: (open: boolean) => void
  setMobile: (isMobile: boolean) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      sidebarOpen: true,
      isMobile: false,

      // Toggle sidebar state
      toggleSidebar: () =>
        set((state) => ({ sidebarOpen: !state.sidebarOpen })),

      // Directly set sidebar state
      setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),

      // Update mobile state without overriding user desktop collapsed preference
      setMobile: (isMobile) =>
        set((state) => ({
          isMobile,
          // Collapse sidebar on mobile, keep current preference on desktop
          sidebarOpen: isMobile ? false : state.sidebarOpen,
        })),
    }),
    {
      name: "app-storage",
      // Only persist user sidebar preference, not transient window dimensions
      partialize: (state) => ({
        sidebarOpen: state.sidebarOpen,
      }),
    }
  )
)