"use client"

import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { ReactQueryDevtools } from "@tanstack/react-query-devtools"
import { ThemeProvider as NextThemesProvider } from "next-themes"
import { Toaster } from "sonner"
import { useState, type ReactNode } from "react"
import { isAxiosError } from "axios"

interface ProvidersProps {
  children: ReactNode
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
              // Log error but don't automatically show toast here
              // Let individual hooks handle user-facing errors
              if (isAxiosError(error)) {
                if (error.response) {
                  console.error("Mutation error (server responded):", {
                    status: error.response.status,
                    url: error.config?.url,
                    method: error.config?.method,
                    data: error.response.data,
                  })
                } else if (error.request) {
                  console.error("Mutation error (no response received):", {
                    url: error.config?.url,
                    method: error.config?.method,
                    baseURL: error.config?.baseURL,
                    message: error.message,
                  })
                } else {
                  console.error("Mutation error (request setup failed):", error.message)
                }
              } else {
                console.error("Mutation error:", error)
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