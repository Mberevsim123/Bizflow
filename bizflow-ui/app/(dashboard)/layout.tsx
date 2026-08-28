"use client"

import { useEffect, useState } from "react"
import { usePathname } from "next/navigation"
import { Sidebar, Header, MobileNav, Breadcrumb } from "@/components/layout"
import { useAppStore, useOrganizationStore, useAuthStore } from "@/stores"
import { cn } from "@/lib/utils"

interface DashboardLayoutProps {
  children: React.ReactNode
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const pathname = usePathname()
  const { sidebarOpen, setMobile } = useAppStore()
  const { isLoading: orgLoading, setLoading: setOrgLoading } = useOrganizationStore()
  const { isLoading: authLoading, setLoading: setAuthLoading } = useAuthStore()
  const [mounted, setMounted] = useState(false)

  // Clear stuck loading states after mount timeout safety net
  useEffect(() => {
    setMounted(true)

    const timer = setTimeout(() => {
      if (orgLoading) setOrgLoading(false)
      if (authLoading) setAuthLoading(false)
    }, 1500)

    return () => clearTimeout(timer)
  }, [orgLoading, authLoading, setOrgLoading, setAuthLoading])

  // Handle mobile detection
  useEffect(() => {
    const checkMobile = () => {
      setMobile(window.innerWidth < 1024)
    }

    checkMobile()
    window.addEventListener("resize", checkMobile)
    return () => window.removeEventListener("resize", checkMobile)
  }, [setMobile])

  // Close sidebar on route change (mobile)
  useEffect(() => {
    if (window.innerWidth < 1024) {
      useAppStore.getState().setSidebarOpen(false)
    }
  }, [pathname])

  // Show quick spinner during initial hydration or active auth check
  if (!mounted || (authLoading && orgLoading)) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-xs font-medium text-muted-foreground">Loading workspace...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar */}
      <Sidebar />

      {/* Main Content */}
      <div
        className={cn(
          "flex flex-1 flex-col transition-all duration-300",
          sidebarOpen ? "lg:ml-64" : "lg:ml-[70px]"
        )}
      >
        {/* Header */}
        <Header />

        {/* Page Content */}
        <main className="flex-1 pb-20 lg:pb-6">
          <div className="container mx-auto px-4 py-4 md:px-6">
            {/* Breadcrumb */}
            <Breadcrumb className="mb-4" />

            {/* Render Dashboard Page */}
            {children}
          </div>
        </main>

        {/* Mobile Navigation */}
        <MobileNav />
      </div>
    </div>
  )
}