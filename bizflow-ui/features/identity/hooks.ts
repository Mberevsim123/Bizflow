import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { useAuthStore } from "@/stores"
import { setAuthToken, setRefreshToken, clearAuth } from "@/lib/api-client"
import * as api from "./api"
import { ROUTES, createUrlWithParams } from "@/lib/constants"
import type { User } from "@/types/api.types"

// ===== Query Keys =====
export const authKeys = {
  me: ["auth", "me"] as const,
  status: ["auth", "status"] as const,
}

// ===== Hooks =====

export function useMe() {
  return useQuery({
    queryKey: authKeys.me,
    queryFn: api.getMe,
    retry: false,
    staleTime: 5 * 60 * 1000, // 5 minutes
    enabled: false, // Don't auto-fetch, call manually
  })
}

export function useAuthStatus() {
  return useQuery({
    queryKey: authKeys.status,
    queryFn: api.getAuthStatus,
    retry: false,
    staleTime: 2 * 60 * 1000, // 2 minutes
  })
}

export function useLogin() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { setUser, setAuthenticated, setLoading } = useAuthStore()

  return useMutation({
    mutationFn: api.login,
    onMutate: () => {
      setLoading(true)
    },
    onSuccess: async (data) => {
      // 1. Store tokens
      setAuthToken(data.access_token)
      if (data.refresh_token) {
        setRefreshToken(data.refresh_token)
      }

      try {
        // 2. Obtain user details (prefer payload user, fall back to /me)
        let user: User
        if (data.user) {
          user = data.user as User
        } else {
          user = await api.getMe()
        }

        // 3. Update Auth Store
        setUser(user)
        setAuthenticated(true)
        queryClient.setQueryData(authKeys.me, user)

        // 4. Invalidate auth status query
        await queryClient.invalidateQueries({ queryKey: authKeys.status })

        // 5. Navigate to dashboard
        router.push(ROUTES.DASHBOARD)
      } catch (error) {
        // Clear tokens if user resolution fails
        clearAuth()
        setUser(null)
        setAuthenticated(false)
        throw error
      } finally {
        setLoading(false)
      }
    },
    onError: () => {
      setLoading(false)
      clearAuth()
      setUser(null)
      setAuthenticated(false)
    },
  })
}

export function useRegister() {
  const router = useRouter()

  return useMutation({
    mutationFn: api.register,
    onSuccess: (data) => {
      const params = new URLSearchParams()
      const userId = data.id || data.user_id

      if (userId) {
        params.set("userId", userId)
      }
      if (data.phone_number) {
        params.set("phone", data.phone_number)
      }
      if (data.email) {
        params.set("email", data.email)
      }

      // Prioritize phone verification if phone number was provided
      if (data.phone_number) {
        router.push(createUrlWithParams(ROUTES.VERIFY_PHONE, params))
      } else if (data.email) {
        router.push(createUrlWithParams(ROUTES.VERIFY_EMAIL, params))
      } else {
        router.push(ROUTES.LOGIN)
      }
    },
  })
}

export function useLogout() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { logout, setLoading } = useAuthStore()

  return useMutation({
    mutationFn: async () => {
      const match = document.cookie.match(/(?:^|; )bizflow_refresh_token=([^;]*)/)
      const refreshToken = match ? decodeURIComponent(match[1]) : null

      if (refreshToken) {
        try {
          await api.logout(refreshToken)
        } catch {
          // Ignore API error during logout to ensure local cleanup
        }
      }
    },
    onMutate: () => {
      setLoading(true)
    },
    onSettled: () => {
      clearAuth()
      logout()
      setLoading(false)
      queryClient.clear()
      router.push(ROUTES.LOGIN)
    },
  })
}

export function useChangePassword() {
  return useMutation({
    mutationFn: api.changePassword,
  })
}

export function useForgotPassword() {
  return useMutation({
    mutationFn: api.forgotPassword,
  })
}

export function useResetPassword() {
  const router = useRouter()

  return useMutation({
    mutationFn: api.resetPassword,
    onSuccess: () => {
      router.push(createUrlWithParams(ROUTES.LOGIN, { reset: "success" }))
    },
  })
}

export function useSendPhoneVerification() {
  return useMutation({
    mutationFn: api.sendPhoneVerification,
  })
}

export function useConfirmPhoneVerification() {
  const router = useRouter()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.confirmPhoneVerification,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: authKeys.status })
      router.push(createUrlWithParams(ROUTES.LOGIN, { verified: "true" }))
    },
  })
}

export function useVerifyEmail() {
  const router = useRouter()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: api.verifyEmail,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: authKeys.status })
      router.push(createUrlWithParams(ROUTES.LOGIN, { verified: "true" }))
    },
  })
}