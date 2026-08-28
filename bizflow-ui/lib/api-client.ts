import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios"
import { useOrganizationStore } from "@/stores"
import { generateUUID } from "@/lib/utils"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"

interface ExtendedAxiosRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
  skipToast?: boolean
}

interface ErrorResponse {
  detail?: string | Record<string, any>
  message?: string | Record<string, any>
  error?: string | Record<string, any>
  errors?: Record<string, string[]>
  status?: number
}

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
  timeout: 30000,
  withCredentials: true,
})

function getCookieValue(key: string): string | null {
  if (typeof document === "undefined") return null
  const match = document.cookie.match(new RegExp(`(?:^|; )${key}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
}

function getOrganizationId(): string | null {
  const state = useOrganizationStore.getState()
  return state.currentOrganization?.id || null
}

function extractErrorMessage(data: unknown, fallback: string): string {
  if (!data) return fallback
  if (typeof data === "string") return data

  if (typeof data === "object") {
    const errObj = data as Record<string, any>

    if (typeof errObj.message === "string") return errObj.message
    if (typeof errObj.detail === "string") return errObj.detail
    if (typeof errObj.error === "string") return errObj.error

    // Handle nested object cases (e.g., detail: { message: "..." } or error: { message: "..." })
    if (typeof errObj.message === "object") return extractErrorMessage(errObj.message, fallback)
    if (typeof errObj.detail === "object") return extractErrorMessage(errObj.detail, fallback)
    if (typeof errObj.error === "object") return extractErrorMessage(errObj.error, fallback)
  }

  return fallback
}

apiClient.interceptors.request.use(
  (config: ExtendedAxiosRequestConfig) => {
    const token = getCookieValue("bizflow_token")
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }

    const orgId = getOrganizationId()
    if (orgId && config.headers) {
      config.headers["X-Organization-ID"] = orgId
    }

    if (config.headers) {
      config.headers["X-Request-ID"] = generateUUID()
    }

    return config
  },
  (error) => Promise.reject(error)
)

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as ExtendedAxiosRequestConfig

    if (!originalRequest) {
      return Promise.reject(error)
    }

    // Handle 401 Unauthorized (Refresh Token Flow)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      try {
        const refreshToken = getCookieValue("bizflow_refresh_token")

        if (refreshToken) {
          const response = await axios.post(`${API_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          })

          const data = response.data.data || response.data
          const accessToken = data.access_token

          if (accessToken) {
            setAuthToken(accessToken)
            originalRequest.headers.Authorization = `Bearer ${accessToken}`

            const orgId = getOrganizationId()
            if (orgId && originalRequest.headers) {
              originalRequest.headers["X-Organization-ID"] = orgId
            }

            return apiClient(originalRequest)
          }
        }
      } catch (_) {
        clearAuth()
        redirectToLogin()
      }
    }

    // Safely parse error details
    if (error.response?.data) {
      const errorData = error.response.data as ErrorResponse
      const errorMessage = extractErrorMessage(
        errorData,
        "An unexpected error occurred"
      )

      ;(error as any).parsedError = {
        message: errorMessage,
        errors: errorData.errors || {},
        status: error.response.status,
      }
    }

    // Handle 403 Forbidden
    if (error.response?.status === 403) {
      const errorMessage = extractErrorMessage(
        error.response?.data,
        "You don't have permission to perform this action."
      )

      const isGetRequest = originalRequest.method?.toLowerCase() === "get"
      const skipToast = originalRequest.skipToast

      // Only display Sonner toast for explicit mutations or non-GET requests to prevent error spam
      if (typeof window !== "undefined" && !isGetRequest && !skipToast) {
        import("sonner").then(({ toast }) => {
          toast.error("Permission Denied", {
            description: errorMessage,
            duration: 5000,
          })
        })
      }
    }

    return Promise.reject(error)
  }
)

export function setAuthToken(token: string): void {
  if (typeof document === "undefined") return
  const isProd = process.env.NODE_ENV === "production"
  document.cookie = `bizflow_token=${encodeURIComponent(
    token
  )}; path=/; max-age=3600; SameSite=Lax${isProd ? "; Secure" : ""}`

  apiClient.defaults.headers.common["Authorization"] = `Bearer ${token}`
}

export function setRefreshToken(token: string): void {
  if (typeof document === "undefined") return
  const isProd = process.env.NODE_ENV === "production"
  document.cookie = `bizflow_refresh_token=${encodeURIComponent(
    token
  )}; path=/; max-age=604800; SameSite=Lax${isProd ? "; Secure" : ""}`
}

export function clearAuth(): void {
  if (typeof document === "undefined") return
  document.cookie = "bizflow_token=; path=/; max-age=0; SameSite=Lax"
  document.cookie = "bizflow_refresh_token=; path=/; max-age=0; SameSite=Lax"
  delete apiClient.defaults.headers.common["Authorization"]
  delete apiClient.defaults.headers.common["X-Organization-ID"]
}

export function getAuthToken(): string | null {
  return getCookieValue("bizflow_token")
}

function redirectToLogin(): void {
  if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
    const currentPath = encodeURIComponent(window.location.pathname + window.location.search)
    window.location.href = `/login?redirect=${currentPath}`
  }
}

export function updateOrganizationContext(orgId: string | null): void {
  if (orgId) {
    apiClient.defaults.headers.common["X-Organization-ID"] = orgId
  } else {
    delete apiClient.defaults.headers.common["X-Organization-ID"]
  }
}