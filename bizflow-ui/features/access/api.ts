/**
 * Access Module - API Client
 */

import { apiClient } from "@/lib/api-client"
import type {
  PermissionListResponse,
  Role,
  RoleDetail,
  RoleListResponse,
  RoleCreateRequest,
  RoleUpdateRequest,
  RoleAssignment,
  RoleAssignmentCreateRequest,
  RoleAssignmentListResponse,
  PermissionCheckRequest,
  PermissionCheckResponse,
  ListPermissionsParams,
  ListRolesParams,
  ListUserAssignmentsParams,
} from "./types"

const BASE_PATH = "/access"

export async function listPermissions(params?: ListPermissionsParams): Promise<PermissionListResponse> {
  const response = await apiClient.get(`${BASE_PATH}/permissions`, { params })
  return response.data.data
}

export async function createRole(data: RoleCreateRequest): Promise<Role> {
  const response = await apiClient.post(`${BASE_PATH}/roles`, data)
  return response.data.data
}

export async function listRoles(params?: ListRolesParams): Promise<RoleListResponse> {
  const response = await apiClient.get(`${BASE_PATH}/roles`, { params })
  return response.data.data
}

export async function getRole(roleId: string): Promise<RoleDetail> {
  const response = await apiClient.get(`${BASE_PATH}/roles/${roleId}`)
  return response.data.data
}

export async function updateRole(roleId: string, data: RoleUpdateRequest): Promise<Role> {
  const response = await apiClient.patch(`${BASE_PATH}/roles/${roleId}`, data)
  return response.data.data
}

export async function deleteRole(roleId: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/roles/${roleId}`)
}

export async function assignRole(data: RoleAssignmentCreateRequest): Promise<RoleAssignment> {
  const response = await apiClient.post(`${BASE_PATH}/assignments`, data)
  return response.data.data
}

export async function revokeAssignment(assignmentId: string): Promise<RoleAssignment> {
  const response = await apiClient.delete(`${BASE_PATH}/assignments/${assignmentId}`)
  return response.data.data
}

export async function listUserAssignments(
  userId: string,
  params?: ListUserAssignmentsParams
): Promise<RoleAssignmentListResponse> {
  const response = await apiClient.get(`${BASE_PATH}/users/${userId}/assignments`, { params })
  return response.data.data
}

export async function checkPermission(data: PermissionCheckRequest): Promise<PermissionCheckResponse> {
  const response = await apiClient.post(`${BASE_PATH}/check`, data)
  return response.data.data
}