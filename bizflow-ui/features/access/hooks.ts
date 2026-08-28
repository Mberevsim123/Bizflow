/**
 * Access Module - React Query Hooks
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"
import * as api from "./api"
import { QUERY_KEYS } from "./constants"
import type {
  Permission,
  RoleCreateRequest,
  RoleUpdateRequest,
  RoleAssignmentCreateRequest,
  PermissionCheckRequest,
  ListPermissionsParams,
  ListRolesParams,
  ListUserAssignmentsParams,
} from "./types"

// ===== Safe Error Message Helper =====

function getErrorMessage(error: unknown): string {
  if (!error) return "An unexpected error occurred"

  if (typeof error === "string") return error

  if (typeof error === "object" && error !== null) {
    // Check for parsedError from API client
    if ("parsedError" in error && typeof error.parsedError === "object") {
      const parsed = error.parsedError as { message?: string }
      if (parsed.message && typeof parsed.message === "string") {
        return parsed.message
      }
    }

    // Check for error.message
    if ("message" in error && typeof error.message === "string") {
      return error.message
    }

    // Check for error.detail (backend)
    if ("detail" in error && typeof error.detail === "string") {
      return error.detail
    }
  }

  return "An unexpected error occurred"
}

// ===== Permission Hooks =====

export function usePermissions(params?: ListPermissionsParams) {
  return useQuery({
    queryKey: [...QUERY_KEYS.permissions, params],
    queryFn: () => api.listPermissions(params),
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    retry: 2,
  })
}

// ===== Role Hooks =====

export function useRoles(params?: ListRolesParams) {
  return useQuery({
    queryKey: [...QUERY_KEYS.roles, params],
    queryFn: () => api.listRoles(params),
    staleTime: 60 * 1000,
    gcTime: 5 * 60 * 1000,
    retry: 2,
  })
}

export function useRole(id: string | null) {
  return useQuery({
    queryKey: [...QUERY_KEYS.roles, id],
    queryFn: () => api.getRole(id!),
    enabled: !!id,
    staleTime: 60 * 1000,
    gcTime: 5 * 60 * 1000,
    retry: 2,
  })
}

export function useCreateRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: RoleCreateRequest) => api.createRole(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.roles })
      toast.success(`Role "${data.name}" created successfully`)
    },
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

export function useUpdateRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RoleUpdateRequest }) =>
      api.updateRole(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.roles })
      queryClient.invalidateQueries({ queryKey: [...QUERY_KEYS.roles, data.id] })
      toast.success(`Role "${data.name}" updated successfully`)
    },
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

export function useDeleteRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => api.deleteRole(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.roles })
      toast.success("Role deleted successfully")
    },
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

// ===== Assignment Hooks =====

export function useUserAssignments(
  userId: string | null,
  params?: ListUserAssignmentsParams
) {
  return useQuery({
    queryKey: [...QUERY_KEYS.assignments, userId, params],
    queryFn: () => api.listUserAssignments(userId!, params),
    enabled: !!userId,
    staleTime: 60 * 1000,
    gcTime: 5 * 60 * 1000,
    retry: 2,
  })
}

export function useAssignRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: RoleAssignmentCreateRequest) => api.assignRole(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.assignments })
      queryClient.invalidateQueries({
        queryKey: [...QUERY_KEYS.assignments, data.user_id],
      })
      toast.success("Role assigned successfully")
    },
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

export function useRevokeAssignment() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => api.revokeAssignment(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.assignments })
      queryClient.invalidateQueries({
        queryKey: [...QUERY_KEYS.assignments, data.user_id],
      })
      toast.success("Role assignment revoked successfully")
    },
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

// ===== Permission Check Hook =====

export function useCheckPermission() {
  return useMutation({
    mutationFn: (data: PermissionCheckRequest) => api.checkPermission(data),
    onError: (error: unknown) => {
      const message = getErrorMessage(error)
      toast.error("Error", { description: message })
    },
  })
}

// ===== Utility Hook =====

export function useUserPermissions(
  userIdOrOptions: string | null | { userId: string | null; enabled?: boolean }
) {
  const userId =
    typeof userIdOrOptions === "object" && userIdOrOptions !== null
      ? userIdOrOptions.userId
      : userIdOrOptions

  const enabled =
    typeof userIdOrOptions === "object" && userIdOrOptions !== null
      ? userIdOrOptions.enabled ?? !!userId
      : !!userId

  const { data, isLoading, error } = useQuery({
    queryKey: [...QUERY_KEYS.assignments, userId, { active_only: true }],
    queryFn: () => api.listUserAssignments(userId!, { active_only: true }),
    enabled: enabled && !!userId,
    staleTime: 60 * 1000,
    gcTime: 5 * 60 * 1000,
    retry: 2,
  })

  const permissions =
    data?.items
      .flatMap((assignment) => (assignment as any).role?.permissions || [])
      .filter((p): p is Permission => !!p)
      .map((p) => p.code) || []

  return { data: permissions, isLoading, error }
}