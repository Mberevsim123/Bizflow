import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useRouter } from "next/navigation"
import { useOrganizationStore } from "@/stores"
import * as api from "./api"
import { orgKeys, ORGANIZATION_ROUTES } from "./constants"
import type {
  Branch,
  CreateOrganizationRequest,
  UpdateOrganizationRequest,
  CreateBranchRequest,
  UpdateBranchRequest,
  CreateWarehouseRequest,
  UpdateWarehouseRequest,
  CreateMembershipRequest,
  UpdateMembershipRequest,
  InviteRequest,
  Membership,
  Organization,
  Warehouse,
} from "./types"
import { useToast } from "@/hooks"

// ===== Hooks =====

export function useOrganizations(page: number = 1, pageSize: number = 20) {
  const activeOrgId = useOrganizationStore((state) => state.currentOrganization?.id ?? null)

  return useQuery({
    queryKey: orgKeys.list(activeOrgId, page, pageSize),
    queryFn: () => api.getOrganizations(page, pageSize),
    // Don't retry on 403 - it's not going to change
    retry: (failureCount, error: Error & { response?: { status?: number } }) => {
      if (error.response?.status === 403) return false
      return failureCount < 2
    },
    // Don't throw on error - we handle it in the component
    throwOnError: false,
  })
}

export function useOrganization(id: string | null) {
  return useQuery({
    queryKey: orgKeys.detail(id || ""),
    queryFn: () => api.getOrganization(id!),
    enabled: !!id,
  })
}

export function useBranches(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
) {
  return useQuery({
    queryKey: orgKeys.branches(organizationId, page, pageSize, includeInactive),
    queryFn: () => api.getBranches(organizationId, page, pageSize, includeInactive),
    enabled: Boolean(organizationId),
  })
}

export function useWarehouses(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
) {
  return useQuery({
    queryKey: orgKeys.warehouses(organizationId, page, pageSize, includeInactive),
    queryFn: () => api.getWarehouses(organizationId, page, pageSize, includeInactive),
    enabled: Boolean(organizationId),
  })
}

export function useMembers(
  organizationId: string,
  page: number = 1,
  pageSize: number = 20,
  includeInactive: boolean = false
) {
  return useQuery({
    queryKey: orgKeys.members(organizationId, page, pageSize, includeInactive),
    queryFn: () => api.getMembers(organizationId, page, pageSize, includeInactive),
    enabled: Boolean(organizationId),
  })
}

// ===== Mutations =====

export function useCreateOrganization() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const setCurrentOrganization = useOrganizationStore((state) => state.setCurrentOrganization)

  return useMutation<Awaited<ReturnType<typeof api.createOrganization>>, Error, CreateOrganizationRequest>({
    mutationFn: api.createOrganization,
    onSuccess: (org: Organization) => {
      useOrganizationStore.getState().addOrganization(org)
      setCurrentOrganization(org)

      queryClient.invalidateQueries({ queryKey: orgKeys.lists() })
      toast.success("Organization created", "Your organization has been created successfully")

      router.push(ORGANIZATION_ROUTES.DETAIL(org.id))
    },
    onError: (error: Error) => {
      toast.error("Failed to create organization", error.message)
    },
  })
}

export function useUpdateOrganization() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const setCurrentOrganization = useOrganizationStore((state) => state.setCurrentOrganization)

  return useMutation<
    Awaited<ReturnType<typeof api.updateOrganization>>,
    Error,
    { id: string; data: UpdateOrganizationRequest }
  >({
    mutationFn: ({ id, data }) => api.updateOrganization(id, data),
    onSuccess: (org: Organization) => {
      if (org) {
        setCurrentOrganization(org)
      }
      const orgId = org.id
      queryClient.invalidateQueries({ queryKey: orgKeys.lists() })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      toast.success("Organization updated", "Organization has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update organization", error.message)
    },
  })
}

export function useDeleteOrganization() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<void, Error, string>({
    mutationFn: api.deleteOrganization,
    onSuccess: (_, id) => {
      useOrganizationStore.getState().removeOrganization(id)
      queryClient.invalidateQueries({ queryKey: orgKeys.lists() })
      queryClient.removeQueries({ queryKey: orgKeys.detail(id) })
      toast.success("Organization deleted", "Organization has been deleted successfully")
      router.push(ORGANIZATION_ROUTES.LIST)
    },
    onError: (error: Error) => {
      toast.error("Failed to delete organization", error.message)
    },
  })
}

export function useCreateBranch() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.createBranch>>,
    Error,
    { orgId: string; data: CreateBranchRequest }
  >({
    mutationFn: ({ orgId, data }) => api.createBranch(orgId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: orgKeys.branchesPrefix(orgId) })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      toast.success("Branch created", "Branch has been created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create branch", error.message)
    },
  })
}

export function useUpdateBranch() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.updateBranch>>,
    Error,
    { organizationId: string; branchId: string; data: UpdateBranchRequest }
  >({
    mutationFn: ({ organizationId, branchId, data }) =>
      api.updateBranch(organizationId, branchId, data),
    onSuccess: (branch: Branch) => {
      const orgId = branch.organization_id
      if (orgId) {
        queryClient.invalidateQueries({ queryKey: orgKeys.branchesPrefix(orgId) })
        queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      }
      toast.success("Branch updated", "Branch has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update branch", error.message)
    },
  })
}

export function useCreateWarehouse() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.createWarehouse>>,
    Error,
    { orgId: string; data: CreateWarehouseRequest }
  >({
    mutationFn: ({ orgId, data }) => api.createWarehouse(orgId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: orgKeys.warehousesPrefix(orgId) })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      toast.success("Warehouse created", "Warehouse has been created successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to create warehouse", error.message)
    },
  })
}

export function useUpdateWarehouse() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.updateWarehouse>>,
    Error,
    { organizationId: string; warehouseId: string; data: UpdateWarehouseRequest }
  >({
    mutationFn: ({ organizationId, warehouseId, data }) =>
      api.updateWarehouse(organizationId, warehouseId, data),
    onSuccess: (warehouse: Warehouse) => {
      const orgId = warehouse.organization_id
      if (orgId) {
        queryClient.invalidateQueries({ queryKey: orgKeys.warehousesPrefix(orgId) })
        queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      }
      toast.success("Warehouse updated", "Warehouse has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update warehouse", error.message)
    },
  })
}

export function useAddMember() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.addMember>>,
    Error,
    { orgId: string; data: CreateMembershipRequest }
  >({
    mutationFn: ({ orgId, data }) => api.addMember(orgId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: orgKeys.membersPrefix(orgId) })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      toast.success("Member added", "Member has been added successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to add member", error.message)
    },
  })
}

export function useUpdateMember() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.updateMember>>,
    Error,
    { organizationId: string; membershipId: string; data: UpdateMembershipRequest }
  >({
    mutationFn: ({ organizationId, membershipId, data }) =>
      api.updateMember(organizationId, membershipId, data),
    onSuccess: (member: Membership) => {
      const orgId = member.organization_id
      if (orgId) {
        queryClient.invalidateQueries({ queryKey: orgKeys.membersPrefix(orgId) })
        queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      }
      toast.success("Member updated", "Member role has been updated successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to update member", error.message)
    },
  })
}

export function useRemoveMember() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    void,
    Error,
    { organizationId: string; membershipId: string }
  >({
    mutationFn: ({ organizationId, membershipId }) =>
      api.removeMember(organizationId, membershipId),
    onSuccess: (_, { organizationId }) => {
      queryClient.invalidateQueries({ queryKey: orgKeys.membersPrefix(organizationId) })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(organizationId) })
      toast.success("Member removed", "Member has been removed successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to remove member", error.message)
    },
  })
}

export function useInviteMember() {
  const queryClient = useQueryClient()
  const { toast } = useToast()

  return useMutation<
    Awaited<ReturnType<typeof api.inviteMember>>,
    Error,
    { orgId: string; data: InviteRequest }
  >({
    mutationFn: ({ orgId, data }) => api.inviteMember(orgId, data),
    onSuccess: (_, { orgId }) => {
      queryClient.invalidateQueries({ queryKey: orgKeys.membersPrefix(orgId) })
      queryClient.invalidateQueries({ queryKey: orgKeys.detail(orgId) })
      toast.success("Invitation sent", "Invitation has been sent successfully")
    },
    onError: (error: Error) => {
      toast.error("Failed to send invitation", error.message)
    },
  })
}
