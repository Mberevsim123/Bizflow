"use client"

import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query"
import { ReactQueryDevtools } from "@tanstack/react-query-devtools"
import { ThemeProvider as NextThemesProvider } from "next-themes"
import { Toaster } from "sonner"
import { useEffect, useState, type ReactNode } from "react"
import { isAxiosError } from "axios"
import { useLoadUserPermissions } from "@/hooks/use-permissions"
import { clearAuth, getAuthToken } from "@/lib/api-client"
import { useAuthStore, useOrganizationStore, usePermissionStore } from "@/stores"
import * as organizationApi from "@/features/organization/api"

interface ProvidersProps {
  children: ReactNode
}

function serializeErrorData(data: unknown): string {
  if (typeof data === "string") return data

  try {
    return JSON.stringify(data)
  } catch {
    return String(data)
  }
}

function logMutationDiagnostic(label: string, data: unknown): void {
  if (process.env.NODE_ENV !== "development") return

  console.debug(`${label}: ${serializeErrorData(data)}`)
}

function PermissionBootstrap() {
  useLoadUserPermissions()
  return null
}

function AuthBootstrap() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const setUser = useAuthStore((state) => state.setUser)
  const setAuthenticated = useAuthStore((state) => state.setAuthenticated)
  const setAuthLoading = useAuthStore((state) => state.setLoading)
  const setOrganizations = useOrganizationStore((state) => state.setOrganizations)
  const setOrganizationLoading = useOrganizationStore((state) => state.setLoading)
  const clearUserPermissions = usePermissionStore((state) => state.clearUserPermissions)

  useEffect(() => {
    const clearSessionState = () => {
      clearAuth()
      setUser(null)
      setAuthenticated(false)
      setAuthLoading(false)
      setOrganizations([])
      setOrganizationLoading(false)
      clearUserPermissions()
    }

    if (isAuthenticated && !getAuthToken()) {
      clearSessionState()
      return
    }

    if (!isAuthenticated && getAuthToken()) {
      setAuthenticated(true)
      setAuthLoading(false)
    }

    window.addEventListener("bizflow:auth-expired", clearSessionState)
    return () => {
      window.removeEventListener("bizflow:auth-expired", clearSessionState)
    }
  }, [
    clearUserPermissions,
    isAuthenticated,
    setAuthenticated,
    setAuthLoading,
    setOrganizationLoading,
    setOrganizations,
    setUser,
  ])

  return null
}

function OrganizationBootstrap() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const setOrganizations = useOrganizationStore((state) => state.setOrganizations)
  const setFirstTimeUser = useOrganizationStore((state) => state.setFirstTimeUser)
  const setLoading = useOrganizationStore((state) => state.setLoading)

  const { data, error, isLoading } = useQuery({
    queryKey: ["organizations", "bootstrap"],
    queryFn: () => organizationApi.getOrganizations(1, 100),
    enabled: isAuthenticated,
    retry: (failureCount, queryError: Error & { response?: { status?: number } }) => {
      if (queryError.response?.status === 401 || queryError.response?.status === 403) return false
      return failureCount < 2
    },
    throwOnError: false,
  })

  useEffect(() => {
    if (!isAuthenticated) {
      setOrganizations([])
      setFirstTimeUser(false)
      setLoading(false)
      return
    }

    if (isLoading) {
      setLoading(true)
      return
    }

    const status = typeof error === "object" && error !== null && "response" in error
      ? (error as { response?: { status?: number } }).response?.status
      : undefined

    if (status === 403 || status === 404) {
      setOrganizations([])
      setFirstTimeUser(true)
      setLoading(false)
      return
    }

    if (data) {
      setOrganizations(data.items ?? [])
      setFirstTimeUser((data.items ?? []).length === 0)
      setLoading(false)
      return
    }

    if (error) {
      setLoading(false)
    }
  }, [
    data,
    error,
    isAuthenticated,
    isLoading,
    setFirstTimeUser,
    setLoading,
    setOrganizations,
  ])

  return null
}

export function Providers({ children }: ProvidersProps) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            gcTime: 5 * 60 * 1000,
            refetchOnWindowFocus: false,
            retry: 1,
            refetchOnMount: true,
          },
          mutations: {
            retry: 0,
            onError: (error) => {
              // Individual hooks own user-facing errors. Keep global diagnostics
              // out of console.error so handled 4xx mutations do not trigger
              // the Next.js development error overlay.
              if (isAxiosError(error)) {
                if (error.response) {
                  logMutationDiagnostic(
                    "Mutation error (server responded)",
                    {
                      status: error.response.status,
                      url: error.config?.url,
                      method: error.config?.method,
                      data: error.response.data,
                    }
                  )
                } else if (error.request) {
                  logMutationDiagnostic(
                    "Mutation error (no response received)",
                    {
                      url: error.config?.url,
                      method: error.config?.method,
                      baseURL: error.config?.baseURL,
                      message: error.message,
                    }
                  )
                } else {
                  logMutationDiagnostic(
                    "Mutation error (request setup failed)",
                    error.message
                  )
                }
              } else {
                logMutationDiagnostic("Mutation error", error)
              }
            },
          },
        },
      })
  )

  return (
    <QueryClientProvider client={queryClient}>
      <NextThemesProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
        storageKey="bizflow-theme"
      >
        <AuthBootstrap />
        <OrganizationBootstrap />
        <PermissionBootstrap />
        {children}
        <Toaster
          position="top-right"
          richColors
          closeButton
          toastOptions={{
            duration: 5000,
            className: "border border-border font-sans",
            style: {
              background: "hsl(var(--background))",
              color: "hsl(var(--foreground))",
            },
          }}
        />
      </NextThemesProvider>
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  )
}
