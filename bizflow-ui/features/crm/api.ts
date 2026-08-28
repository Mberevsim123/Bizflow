import { apiClient } from "@/lib/api-client"
import type {
  Customer,
  CustomerDetail,
  Supplier,
  Contact,
  Lead,
  Opportunity,
  Communication,
  Activity,
  Note,
  CustomerGroup,
  CustomerSegment,
  CreateCustomerRequest,
  UpdateCustomerRequest,
  CreateSupplierRequest,
  UpdateSupplierRequest,
  CreateContactRequest,
  UpdateContactRequest,
  CreateLeadRequest,
  UpdateLeadRequest,
  CreateOpportunityRequest,
  UpdateOpportunityRequest,
  CreateCommunicationRequest,
  CreateActivityRequest,
  UpdateActivityRequest,
  CreateNoteRequest,
  UpdateNoteRequest,
  CreateGroupRequest,
  UpdateGroupRequest,
  CreateCustomerSegmentRequest,
  UpdateCustomerSegmentRequest,
} from "./types"
import type { PaginatedResponse } from "@/types/api.types"

const BASE_PATH = "/crm"

// ===== Parameter Interfaces =====

export interface BaseFilterParams {
  organizationId: string
  page?: number
  pageSize?: number
  search?: string
}

export interface GetCustomersParams extends BaseFilterParams {
  status?: string
  customerType?: string
  industry?: string
}

export interface GetSuppliersParams extends BaseFilterParams {
  status?: string
  industry?: string
}

export interface GetContactsParams extends BaseFilterParams {
  customerId?: string
  supplierId?: string
  isActive?: boolean
}

export interface GetLeadsParams extends BaseFilterParams {
  status?: string
  source?: string
  assignedTo?: string
  minScore?: number
  maxScore?: number
}

export interface GetOpportunitiesParams extends BaseFilterParams {
  stage?: string
  assignedTo?: string
  customerId?: string
  minValue?: number
  maxValue?: number
  minProbability?: number
  maxProbability?: number
}

export interface GetCommunicationsParams extends Omit<BaseFilterParams, "search"> {
  customerId?: string
  supplierId?: string
  leadId?: string
  opportunityId?: string
  communicationType?: string
  direction?: string
}

export interface GetActivitiesParams extends BaseFilterParams {
  status?: string
  activityType?: string
  assignedTo?: string
  customerId?: string
  dueDateStart?: string
  dueDateEnd?: string
}

export interface GetNotesParams extends Omit<BaseFilterParams, "search"> {
  customerId?: string
  leadId?: string
  opportunityId?: string
  contactId?: string
  pinned?: boolean
}

export interface GetCustomerGroupsParams extends BaseFilterParams {
  includeInactive?: boolean
}

export interface GetCustomerSegmentsParams extends Omit<BaseFilterParams, "search"> {
  includeInactive?: boolean
}

// ===== Customer API Calls =====

export async function createCustomer(data: CreateCustomerRequest): Promise<Customer> {
  const response = await apiClient.post(`${BASE_PATH}/customers`, data)
  return response.data.data
}

export async function getCustomers(params: GetCustomersParams): Promise<PaginatedResponse<Customer>> {
  const response = await apiClient.get(`${BASE_PATH}/customers`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      status: params.status,
      customer_type: params.customerType,
      industry: params.industry,
      search: params.search,
    },
  })
  return response.data.data
}

export async function getCustomer(id: string): Promise<CustomerDetail> {
  const response = await apiClient.get(`${BASE_PATH}/customers/${id}`)
  return response.data.data
}

export async function updateCustomer(id: string, data: UpdateCustomerRequest): Promise<Customer> {
  const response = await apiClient.patch(`${BASE_PATH}/customers/${id}`, data)
  return response.data.data
}

export async function deleteCustomer(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/customers/${id}`)
}

// ===== Supplier API Calls =====

export async function createSupplier(data: CreateSupplierRequest): Promise<Supplier> {
  const response = await apiClient.post(`${BASE_PATH}/suppliers`, data)
  return response.data.data
}

export async function getSuppliers(params: GetSuppliersParams): Promise<PaginatedResponse<Supplier>> {
  const response = await apiClient.get(`${BASE_PATH}/suppliers`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      status: params.status,
      industry: params.industry,
      search: params.search,
    },
  })
  return response.data.data
}

export async function getSupplier(id: string): Promise<Supplier> {
  const response = await apiClient.get(`${BASE_PATH}/suppliers/${id}`)
  return response.data.data
}

export async function updateSupplier(id: string, data: UpdateSupplierRequest): Promise<Supplier> {
  const response = await apiClient.patch(`${BASE_PATH}/suppliers/${id}`, data)
  return response.data.data
}

export async function deleteSupplier(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/suppliers/${id}`)
}

// ===== Contact API Calls =====

export async function createContact(data: CreateContactRequest): Promise<Contact> {
  const response = await apiClient.post(`${BASE_PATH}/contacts`, data)
  return response.data.data
}

export async function getContacts(params: GetContactsParams): Promise<PaginatedResponse<Contact>> {
  const response = await apiClient.get(`${BASE_PATH}/contacts`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      customer_id: params.customerId,
      supplier_id: params.supplierId,
      is_active: params.isActive,
      search: params.search,
    },
  })
  return response.data.data
}

export async function getContact(id: string): Promise<Contact> {
  const response = await apiClient.get(`${BASE_PATH}/contacts/${id}`)
  return response.data.data
}

export async function updateContact(id: string, data: UpdateContactRequest): Promise<Contact> {
  const response = await apiClient.patch(`${BASE_PATH}/contacts/${id}`, data)
  return response.data.data
}

export async function deleteContact(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/contacts/${id}`)
}

// ===== Lead API Calls =====

export async function createLead(data: CreateLeadRequest): Promise<Lead> {
  const response = await apiClient.post(`${BASE_PATH}/leads`, data)
  return response.data.data
}

export async function getLeads(params: GetLeadsParams): Promise<PaginatedResponse<Lead>> {
  const response = await apiClient.get(`${BASE_PATH}/leads`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      status: params.status,
      source: params.source,
      assigned_to: params.assignedTo,
      search: params.search,
      min_score: params.minScore,
      max_score: params.maxScore,
    },
  })
  return response.data.data
}

export async function getLead(id: string): Promise<Lead> {
  const response = await apiClient.get(`${BASE_PATH}/leads/${id}`)
  return response.data.data
}

export async function updateLead(id: string, data: UpdateLeadRequest): Promise<Lead> {
  const response = await apiClient.patch(`${BASE_PATH}/leads/${id}`, data)
  return response.data.data
}

// The backend creates the new Customer from `customerData` and links the
// lead to it in one transaction, so this reuses CreateCustomerRequest --
// the exact same shape (and validation) POST /customers uses.
export async function convertLead(
  id: string,
  customerData: CreateCustomerRequest
): Promise<{ lead: Lead; customer: Customer }> {
  const response = await apiClient.post(`${BASE_PATH}/leads/${id}/convert`, customerData)
  return response.data.data
}

export async function deleteLead(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/leads/${id}`)
}

// ===== Opportunity API Calls =====

export async function createOpportunity(data: CreateOpportunityRequest): Promise<Opportunity> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities`, data)
  return response.data.data
}

export async function getOpportunities(
  params: GetOpportunitiesParams
): Promise<PaginatedResponse<Opportunity>> {
  const response = await apiClient.get(`${BASE_PATH}/opportunities`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      stage: params.stage,
      assigned_to: params.assignedTo,
      customer_id: params.customerId,
      min_value: params.minValue,
      max_value: params.maxValue,
      min_probability: params.minProbability,
      max_probability: params.maxProbability,
    },
  })
  return response.data.data
}

export async function getOpportunity(id: string): Promise<Opportunity> {
  const response = await apiClient.get(`${BASE_PATH}/opportunities/${id}`)
  return response.data.data
}

export async function updateOpportunity(
  id: string,
  data: UpdateOpportunityRequest
): Promise<Opportunity> {
  const response = await apiClient.patch(`${BASE_PATH}/opportunities/${id}`, data)
  return response.data.data
}

// `win`/`lose` take their arguments in the JSON body (OpportunityWinRequest /
// OpportunityLoseRequest), not as query parameters -- the previous version
// of this client sent them as `params`, which the backend never reads.
export async function winOpportunity(id: string, actualCloseDate?: string): Promise<Opportunity> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities/${id}/win`, {
    actual_close_date: actualCloseDate,
  })
  return response.data.data
}

export async function loseOpportunity(
  id: string,
  lossReason: string,
  actualCloseDate?: string
): Promise<Opportunity> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities/${id}/lose`, {
    loss_reason: lossReason,
    actual_close_date: actualCloseDate,
  })
  return response.data.data
}

export async function deleteOpportunity(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/opportunities/${id}`)
}

// ===== Communication API Calls =====

export async function createCommunication(data: CreateCommunicationRequest): Promise<Communication> {
  const response = await apiClient.post(`${BASE_PATH}/communications`, data)
  return response.data.data
}

export async function getCommunications(
  params: GetCommunicationsParams
): Promise<PaginatedResponse<Communication>> {
  const response = await apiClient.get(`${BASE_PATH}/communications`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      customer_id: params.customerId,
      supplier_id: params.supplierId,
      lead_id: params.leadId,
      opportunity_id: params.opportunityId,
      communication_type: params.communicationType,
      direction: params.direction,
    },
  })
  return response.data.data
}

export async function getCommunication(id: string): Promise<Communication> {
  const response = await apiClient.get(`${BASE_PATH}/communications/${id}`)
  return response.data.data
}

// ===== Activity API Calls =====

export async function createActivity(data: CreateActivityRequest): Promise<Activity> {
  const response = await apiClient.post(`${BASE_PATH}/activities`, data)
  return response.data.data
}

export async function getActivities(
  params: GetActivitiesParams
): Promise<PaginatedResponse<Activity>> {
  const response = await apiClient.get(`${BASE_PATH}/activities`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      status: params.status,
      activity_type: params.activityType,
      assigned_to: params.assignedTo,
      customer_id: params.customerId,
      due_date_start: params.dueDateStart,
      due_date_end: params.dueDateEnd,
    },
  })
  return response.data.data
}

export async function getActivity(id: string): Promise<Activity> {
  const response = await apiClient.get(`${BASE_PATH}/activities/${id}`)
  return response.data.data
}

export async function updateActivity(id: string, data: UpdateActivityRequest): Promise<Activity> {
  const response = await apiClient.patch(`${BASE_PATH}/activities/${id}`, data)
  return response.data.data
}

// `completed_at` goes in the JSON body (ActivityCompleteRequest), not a
// query parameter -- see the note on winOpportunity/loseOpportunity above.
export async function completeActivity(id: string, completedAt?: string): Promise<Activity> {
  const response = await apiClient.post(`${BASE_PATH}/activities/${id}/complete`, {
    completed_at: completedAt,
  })
  return response.data.data
}

export async function deleteActivity(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/activities/${id}`)
}

// ===== Note API Calls =====

export async function createNote(data: CreateNoteRequest): Promise<Note> {
  const response = await apiClient.post(`${BASE_PATH}/notes`, data)
  return response.data.data
}

// Private notes the current user didn't create are excluded server-side
// (CRMService.get_notes enforces this in the query itself), so the list
// this returns is already scoped to what the caller is allowed to see.
export async function getNotes(params: GetNotesParams): Promise<PaginatedResponse<Note>> {
  const response = await apiClient.get(`${BASE_PATH}/notes`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      customer_id: params.customerId,
      lead_id: params.leadId,
      opportunity_id: params.opportunityId,
      contact_id: params.contactId,
      pinned: params.pinned,
    },
  })
  return response.data.data
}

// Returns 403 if the note is private and belongs to someone else
// (CRMService.get_note) -- callers should handle that case explicitly
// rather than treating it like a generic fetch failure.
export async function getNote(id: string): Promise<Note> {
  const response = await apiClient.get(`${BASE_PATH}/notes/${id}`)
  return response.data.data
}

export async function updateNote(id: string, data: UpdateNoteRequest): Promise<Note> {
  const response = await apiClient.patch(`${BASE_PATH}/notes/${id}`, data)
  return response.data.data
}

export async function deleteNote(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/notes/${id}`)
}

// ===== Customer Group API Calls =====

export async function createGroup(data: CreateGroupRequest): Promise<CustomerGroup> {
  const response = await apiClient.post(`${BASE_PATH}/groups`, data)
  return response.data.data
}

export async function getGroups(
  params: GetCustomerGroupsParams
): Promise<PaginatedResponse<CustomerGroup>> {
  const response = await apiClient.get(`${BASE_PATH}/groups`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      include_inactive: params.includeInactive ?? false,
    },
  })
  return response.data.data
}

export async function getGroup(id: string): Promise<CustomerGroup> {
  const response = await apiClient.get(`${BASE_PATH}/groups/${id}`)
  return response.data.data
}

export async function updateGroup(id: string, data: UpdateGroupRequest): Promise<CustomerGroup> {
  const response = await apiClient.patch(`${BASE_PATH}/groups/${id}`, data)
  return response.data.data
}

export async function deleteGroup(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/groups/${id}`)
}

export async function addCustomersToGroup(
  groupId: string,
  customerIds: string[]
): Promise<{ added_count: number }> {
  const response = await apiClient.post(`${BASE_PATH}/groups/${groupId}/customers`, {
    customer_ids: customerIds,
  })
  return response.data.data
}

// NOTE: `customer_ids` is sent as a repeated query parameter here
// (`?customer_ids=a&customer_ids=b`), matching the backend's
// `customer_ids: list[UUID] = Query(...)`. This depends on apiClient's
// axios instance being configured with a paramsSerializer that repeats
// array keys (the default `qs`/URLSearchParams behavior in most setups)
// rather than bracket-suffixing them (`customer_ids[]=`) -- confirm that
// against your actual apiClient config if removals stop working.
export async function removeCustomersFromGroup(
  groupId: string,
  customerIds: string[]
): Promise<{ removed_count: number }> {
  const response = await apiClient.delete(`${BASE_PATH}/groups/${groupId}/customers`, {
    params: {
      customer_ids: customerIds,
    },
  })
  return response.data.data
}

// ===== Customer Segment API Calls =====

export async function createSegment(data: CreateCustomerSegmentRequest): Promise<CustomerSegment> {
  const response = await apiClient.post(`${BASE_PATH}/segments`, data)
  return response.data.data
}

export async function getSegments(
  params: GetCustomerSegmentsParams
): Promise<PaginatedResponse<CustomerSegment>> {
  const response = await apiClient.get(`${BASE_PATH}/segments`, {
    params: {
      organization_id: params.organizationId,
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
      include_inactive: params.includeInactive ?? false,
    },
  })
  return response.data.data
}

export async function getSegment(id: string): Promise<CustomerSegment> {
  const response = await apiClient.get(`${BASE_PATH}/segments/${id}`)
  return response.data.data
}

export async function updateSegment(
  id: string,
  data: UpdateCustomerSegmentRequest
): Promise<CustomerSegment> {
  const response = await apiClient.patch(`${BASE_PATH}/segments/${id}`, data)
  return response.data.data
}

export async function deleteSegment(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/segments/${id}`)
}

// ===== Pipeline Summary API Call =====

export async function getPipelineSummary(
  organizationId: string
): Promise<Array<{ stage: string; count: number; total_value: number; avg_probability: number }>> {
  const response = await apiClient.get(`${BASE_PATH}/pipeline/summary`, {
    params: {
      organization_id: organizationId,
    },
  })
  return response.data.data
}