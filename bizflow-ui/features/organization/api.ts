import { apiClient } from "@/lib/api-client"
import type {
  Organization,
  OrganizationDetail,
  Branch,
  Warehouse,
  Membership,
  MembershipWithUser,
  CreateOrganizationRequest,
  UpdateOrganizationRequest,
  CreateBranchRequest,
  UpdateBranchRequest,
  CreateWarehouseRequest,
  UpdateWarehouseRequest,
  CreateMembershipRequest,
  UpdateMembershipRequest,
  InviteRequest,
  InviteResponse,
} from "./types"
import type { PaginatedResponse } from "@/lib/api-types"

const BASE_PATH = "/organizations"

function orgHeader(organizationId: string) {
  return { headers: { "X-Organization-ID": organizationId } }
}

// ===== Organization API Calls =====

export async function createOrganization(data: CreateOrganizationRequest): Promise<Organization> {
  const response = await apiClient.post(BASE_PATH, data)
  return response.data.data
}

export async function getOrganizations(
  page: number = 1,
  pageSize: number = 20
): Promise<PaginatedResponse<Organization>> {
  const response = await apiClient.get(BASE_PATH, {
    params: { page, page_size: pageSize },
  })
  return response.data.data
}

export async function getOrganization(id: string): Promise<OrganizationDetail> {
  const response = await apiClient.get(`${BASE_PATH}/${id}`)
  return response.data.data
}

export async function updateOrganization(id: string, data: UpdateOrganizationRequest): Promise<Organization> {
  const response = await apiClient.patch(`${BASE_PATH}/${id}`, data)
  return response.data.data
}

export async function deleteOrganization(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/${id}`)
}

// ===== Branch API Calls =====

export async function createBranch(
  organizationId: string,
  data: CreateBranchRequest
): Promise<Branch> {
  const response = await apiClient.post(`${BASE_PATH}/${organizationId}/branches`, data)
  return response.data.data
}

export async function getBranches(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
): Promise<PaginatedResponse<Branch>> {
  const response = await apiClient.get(`${BASE_PATH}/${organizationId}/branches`, {
    params: { page, page_size: pageSize, include_inactive: includeInactive },
  })
  return response.data.data
}

export async function updateBranch(
  organizationId: string,
  branchId: string,
  data: UpdateBranchRequest
): Promise<Branch> {
  const response = await apiClient.patch(`${BASE_PATH}/branches/${branchId}`, data, orgHeader(organizationId))
  return response.data.data
}

// ===== Warehouse API Calls =====

export async function createWarehouse(
  organizationId: string,
  data: CreateWarehouseRequest
): Promise<Warehouse> {
  const response = await apiClient.post(`${BASE_PATH}/${organizationId}/warehouses`, data)
  return response.data.data
}

export async function getWarehouses(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
): Promise<PaginatedResponse<Warehouse>> {
  const response = await apiClient.get(`${BASE_PATH}/${organizationId}/warehouses`, {
    params: { page, page_size: pageSize, include_inactive: includeInactive },
  })
  return response.data.data
}

export async function updateWarehouse(
  organizationId: string,
  warehouseId: string,
  data: UpdateWarehouseRequest
): Promise<Warehouse> {
  const response = await apiClient.patch(`${BASE_PATH}/warehouses/${warehouseId}`, data, orgHeader(organizationId))
  return response.data.data
}

// ===== Membership API Calls =====

export async function addMember(
  organizationId: string,
  data: CreateMembershipRequest
): Promise<Membership> {
  const response = await apiClient.post(`${BASE_PATH}/${organizationId}/members`, data)
  return response.data.data
}

export async function getMembers(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
): Promise<PaginatedResponse<MembershipWithUser>> {
  const response = await apiClient.get(`${BASE_PATH}/${organizationId}/members`, {
    params: { page, page_size: pageSize, include_inactive: includeInactive },
  })
  return response.data.data
}

export async function updateMember(
  organizationId: string,
  membershipId: string,
  data: UpdateMembershipRequest
): Promise<Membership> {
  const response = await apiClient.patch(`${BASE_PATH}/members/${membershipId}`, data, orgHeader(organizationId))
  return response.data.data
}

export async function removeMember(organizationId: string, membershipId: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/members/${membershipId}`, orgHeader(organizationId))
}

// ===== Invite API Calls =====

export async function inviteMember(
  organizationId: string,
  data: InviteRequest
): Promise<InviteResponse> {
  const response = await apiClient.post(`${BASE_PATH}/${organizationId}/invite`, data)
  return response.data.data
}
