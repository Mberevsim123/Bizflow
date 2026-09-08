// ============================================================
// FILE: features/crm/api.ts
// ============================================================

import { apiClient } from "@/lib/api-client";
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
  PipelineStageSummary,
  CreateCustomer,
  UpdateCustomer,
  CreateSupplier,
  UpdateSupplier,
  CreateContact,
  UpdateContact,
  CreateLead,
  UpdateLead,
  LeadConvert,
  CreateOpportunity,
  UpdateOpportunity,
  WinOpportunity,
  LoseOpportunity,
  CreateCommunication,
  CreateActivity,
  UpdateActivity,
  CompleteActivity,
  CreateNote,
  UpdateNote,
  CreateGroup,
  UpdateGroup,
  CustomerGroupAdd,
  CreateSegment,
  UpdateSegment,
  PaginationParams,
  APIResponse,
} from "./schemas";

import { PaginatedResponse } from "@/lib/api-types";

// ============================================================================
// Constants
// ============================================================================

const BASE_PATH = "/crm";

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Builds query parameters from an object, filtering out undefined/null values
 * and converting camelCase to snake_case for API compatibility.
 */
function buildQueryParams<T extends Record<string, unknown>>(params: T): Record<string, unknown> {
  return Object.entries(params).reduce<Record<string, unknown>>((acc, [key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      // Convert camelCase to snake_case
      const snakeKey = key.replace(/([A-Z])/g, "_$1").toLowerCase();
      acc[snakeKey] = value;
    }
    return acc;
  }, {});
}

// ============================================================================
// Filter Parameter Interfaces (Match Backend Query Parameters)
// ============================================================================

export interface CustomerFilters extends PaginationParams {
  status?: string;
  customer_type?: string;
  industry?: string;
  search?: string;
}

export interface SupplierFilters extends PaginationParams {
  status?: string;
  industry?: string;
  search?: string;
}

export interface ContactFilters extends PaginationParams {
  customer_id?: string;
  supplier_id?: string;
  is_active?: boolean;
  search?: string;
}

export interface LeadFilters extends PaginationParams {
  status?: string;
  source?: string;
  assigned_to?: string;
  search?: string;
  min_score?: number;
  max_score?: number;
}

export interface OpportunityFilters extends PaginationParams {
  stage?: string;
  assigned_to?: string;
  customer_id?: string;
  min_value?: number;
  max_value?: number;
  min_probability?: number;
  max_probability?: number;
}

export interface CommunicationFilters extends PaginationParams {
  customer_id?: string;
  supplier_id?: string;
  lead_id?: string;
  opportunity_id?: string;
  communication_type?: string;
  direction?: string;
}

export interface ActivityFilters extends PaginationParams {
  status?: string;
  activity_type?: string;
  assigned_to?: string;
  customer_id?: string;
  due_date_start?: string;
  due_date_end?: string;
}

export interface NoteFilters extends PaginationParams {
  customer_id?: string;
  lead_id?: string;
  opportunity_id?: string;
  contact_id?: string;
  pinned?: boolean;
}

export interface GroupFilters extends PaginationParams {
  include_inactive?: boolean;
}

export interface SegmentFilters extends PaginationParams {
  include_inactive?: boolean;
}

// ============================================================================
// Customer API
// ============================================================================

/**
 * Create a new customer
 * POST /api/crm/customers
 */
export async function createCustomer(data: CreateCustomer): Promise<APIResponse<Customer>> {
  const response = await apiClient.post(`${BASE_PATH}/customers`, data);
  return response.data;
}

/**
 * Get customers with filters
 * GET /api/crm/customers
 */
export async function getCustomers(
  organizationId: string,
  filters?: CustomerFilters
): Promise<APIResponse<PaginatedResponse<Customer>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    status: filters?.status,
    customer_type: filters?.customer_type,
    industry: filters?.industry,
    search: filters?.search,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/customers`, { params: queryParams });
  return response.data;
}

/**
 * Get customer by ID with relationships
 * GET /api/crm/customers/{customer_id}
 */
export async function getCustomer(id: string): Promise<APIResponse<CustomerDetail>> {
  const response = await apiClient.get(`${BASE_PATH}/customers/${id}`);
  return response.data;
}

/**
 * Update a customer
 * PATCH /api/crm/customers/{customer_id}
 */
export async function updateCustomer(id: string, data: UpdateCustomer): Promise<APIResponse<Customer>> {
  const response = await apiClient.patch(`${BASE_PATH}/customers/${id}`, data);
  return response.data;
}

/**
 * Soft delete a customer
 * DELETE /api/crm/customers/{customer_id}
 */
export async function deleteCustomer(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/customers/${id}`);
}

// ============================================================================
// Supplier API
// ============================================================================

/**
 * Create a new supplier
 * POST /api/crm/suppliers
 */
export async function createSupplier(data: CreateSupplier): Promise<APIResponse<Supplier>> {
  const response = await apiClient.post(`${BASE_PATH}/suppliers`, data);
  return response.data;
}

/**
 * Get suppliers with filters
 * GET /api/crm/suppliers
 */
export async function getSuppliers(
  organizationId: string,
  filters?: SupplierFilters
): Promise<APIResponse<PaginatedResponse<Supplier>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    status: filters?.status,
    industry: filters?.industry,
    search: filters?.search,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/suppliers`, { params: queryParams });
  return response.data;
}

/**
 * Get supplier by ID
 * GET /api/crm/suppliers/{supplier_id}
 */
export async function getSupplier(id: string): Promise<APIResponse<Supplier>> {
  const response = await apiClient.get(`${BASE_PATH}/suppliers/${id}`);
  return response.data;
}

/**
 * Update a supplier
 * PATCH /api/crm/suppliers/{supplier_id}
 */
export async function updateSupplier(id: string, data: UpdateSupplier): Promise<APIResponse<Supplier>> {
  const response = await apiClient.patch(`${BASE_PATH}/suppliers/${id}`, data);
  return response.data;
}

/**
 * Soft delete a supplier
 * DELETE /api/crm/suppliers/{supplier_id}
 */
export async function deleteSupplier(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/suppliers/${id}`);
}

// ============================================================================
// Contact API
// ============================================================================

/**
 * Create a new contact
 * POST /api/crm/contacts
 * 
 * Note: Exactly one of customer_id or supplier_id must be provided.
 */
export async function createContact(data: CreateContact): Promise<APIResponse<Contact>> {
  const response = await apiClient.post(`${BASE_PATH}/contacts`, data);
  return response.data;
}

/**
 * Get contacts with filters
 * GET /api/crm/contacts
 */
export async function getContacts(
  organizationId: string,
  filters?: ContactFilters
): Promise<APIResponse<PaginatedResponse<Contact>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    customer_id: filters?.customer_id,
    supplier_id: filters?.supplier_id,
    is_active: filters?.is_active,
    search: filters?.search,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/contacts`, { params: queryParams });
  return response.data;
}

/**
 * Get contact by ID
 * GET /api/crm/contacts/{contact_id}
 */
export async function getContact(id: string): Promise<APIResponse<Contact>> {
  const response = await apiClient.get(`${BASE_PATH}/contacts/${id}`);
  return response.data;
}

/**
 * Update a contact
 * PATCH /api/crm/contacts/{contact_id}
 */
export async function updateContact(id: string, data: UpdateContact): Promise<APIResponse<Contact>> {
  const response = await apiClient.patch(`${BASE_PATH}/contacts/${id}`, data);
  return response.data;
}

/**
 * Delete a contact
 * DELETE /api/crm/contacts/{contact_id}
 */
export async function deleteContact(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/contacts/${id}`);
}

// ============================================================================
// Lead API
// ============================================================================

/**
 * Create a new lead
 * POST /api/crm/leads
 * 
 * Note: status cannot be CONVERTED (use convertLead instead).
 */
export async function createLead(data: CreateLead): Promise<APIResponse<Lead>> {
  const response = await apiClient.post(`${BASE_PATH}/leads`, data);
  return response.data;
}

/**
 * Get leads with filters
 * GET /api/crm/leads
 */
export async function getLeads(
  organizationId: string,
  filters?: LeadFilters
): Promise<APIResponse<PaginatedResponse<Lead>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    status: filters?.status,
    source: filters?.source,
    assigned_to: filters?.assigned_to,
    search: filters?.search,
    min_score: filters?.min_score,
    max_score: filters?.max_score,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/leads`, { params: queryParams });
  return response.data;
}

/**
 * Get lead by ID
 * GET /api/crm/leads/{lead_id}
 */
export async function getLead(id: string): Promise<APIResponse<Lead>> {
  const response = await apiClient.get(`${BASE_PATH}/leads/${id}`);
  return response.data;
}

/**
 * Update a lead
 * PATCH /api/crm/leads/{lead_id}
 * 
 * Note: status cannot be CONVERTED (use convertLead instead).
 */
export async function updateLead(id: string, data: UpdateLead): Promise<APIResponse<Lead>> {
  const response = await apiClient.patch(`${BASE_PATH}/leads/${id}`, data);
  return response.data;
}

/**
 * Convert a lead to a customer
 * POST /api/crm/leads/{lead_id}/convert
 * 
 * Creates a new customer from the lead data and updates the lead status to CONVERTED.
 */
export async function convertLead(id: string, data: LeadConvert): Promise<APIResponse<{ lead: Lead; customer: Customer }>> {
  const response = await apiClient.post(`${BASE_PATH}/leads/${id}/convert`, data);
  return response.data;
}

/**
 * Delete a lead
 * DELETE /api/crm/leads/{lead_id}
 */
export async function deleteLead(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/leads/${id}`);
}

// ============================================================================
// Opportunity API
// ============================================================================

/**
 * Create a new opportunity
 * POST /api/crm/opportunities
 */
export async function createOpportunity(data: CreateOpportunity): Promise<APIResponse<Opportunity>> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities`, data);
  return response.data;
}

/**
 * Get opportunities with filters
 * GET /api/crm/opportunities
 */
export async function getOpportunities(
  organizationId: string,
  filters?: OpportunityFilters
): Promise<APIResponse<PaginatedResponse<Opportunity>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    stage: filters?.stage,
    assigned_to: filters?.assigned_to,
    customer_id: filters?.customer_id,
    min_value: filters?.min_value,
    max_value: filters?.max_value,
    min_probability: filters?.min_probability,
    max_probability: filters?.max_probability,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/opportunities`, { params: queryParams });
  return response.data;
}

/**
 * Get opportunity by ID
 * GET /api/crm/opportunities/{opportunity_id}
 */
export async function getOpportunity(id: string): Promise<APIResponse<Opportunity>> {
  const response = await apiClient.get(`${BASE_PATH}/opportunities/${id}`);
  return response.data;
}

/**
 * Update an opportunity
 * PATCH /api/crm/opportunities/{opportunity_id}
 */
export async function updateOpportunity(id: string, data: UpdateOpportunity): Promise<APIResponse<Opportunity>> {
  const response = await apiClient.patch(`${BASE_PATH}/opportunities/${id}`, data);
  return response.data;
}

/**
 * Mark opportunity as won
 * POST /api/crm/opportunities/{opportunity_id}/win
 */
export async function winOpportunity(id: string, data: WinOpportunity): Promise<APIResponse<Opportunity>> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities/${id}/win`, data);
  return response.data;
}

/**
 * Mark opportunity as lost
 * POST /api/crm/opportunities/{opportunity_id}/lose
 */
export async function loseOpportunity(id: string, data: LoseOpportunity): Promise<APIResponse<Opportunity>> {
  const response = await apiClient.post(`${BASE_PATH}/opportunities/${id}/lose`, data);
  return response.data;
}

/**
 * Delete an opportunity
 * DELETE /api/crm/opportunities/{opportunity_id}
 */
export async function deleteOpportunity(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/opportunities/${id}`);
}

// ============================================================================
// Communication API
// ============================================================================

/**
 * Create a new communication
 * POST /api/crm/communications
 * 
 * Note: Exactly one of customer_id, supplier_id, lead_id, or opportunity_id
 * must be provided. contact_id is optional.
 */
export async function createCommunication(data: CreateCommunication): Promise<APIResponse<Communication>> {
  const response = await apiClient.post(`${BASE_PATH}/communications`, data);
  return response.data;
}

/**
 * Get communications with filters
 * GET /api/crm/communications
 */
export async function getCommunications(
  organizationId: string,
  filters?: CommunicationFilters
): Promise<APIResponse<PaginatedResponse<Communication>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    customer_id: filters?.customer_id,
    supplier_id: filters?.supplier_id,
    lead_id: filters?.lead_id,
    opportunity_id: filters?.opportunity_id,
    communication_type: filters?.communication_type,
    direction: filters?.direction,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/communications`, { params: queryParams });
  return response.data;
}

/**
 * Get communication by ID
 * GET /api/crm/communications/{communication_id}
 */
export async function getCommunication(id: string): Promise<APIResponse<Communication>> {
  const response = await apiClient.get(`${BASE_PATH}/communications/${id}`);
  return response.data;
}

// ============================================================================
// Activity API
// ============================================================================

/**
 * Create a new activity
 * POST /api/crm/activities
 * 
 * Note: Exactly one of customer_id, lead_id, or opportunity_id must be provided.
 */
export async function createActivity(data: CreateActivity): Promise<APIResponse<Activity>> {
  const response = await apiClient.post(`${BASE_PATH}/activities`, data);
  return response.data;
}

/**
 * Get activities with filters
 * GET /api/crm/activities
 */
export async function getActivities(
  organizationId: string,
  filters?: ActivityFilters
): Promise<APIResponse<PaginatedResponse<Activity>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    status: filters?.status,
    activity_type: filters?.activity_type,
    assigned_to: filters?.assigned_to,
    customer_id: filters?.customer_id,
    due_date_start: filters?.due_date_start,
    due_date_end: filters?.due_date_end,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/activities`, { params: queryParams });
  return response.data;
}

/**
 * Get activity by ID
 * GET /api/crm/activities/{activity_id}
 */
export async function getActivity(id: string): Promise<APIResponse<Activity>> {
  const response = await apiClient.get(`${BASE_PATH}/activities/${id}`);
  return response.data;
}

/**
 * Update an activity
 * PATCH /api/crm/activities/{activity_id}
 */
export async function updateActivity(id: string, data: UpdateActivity): Promise<APIResponse<Activity>> {
  const response = await apiClient.patch(`${BASE_PATH}/activities/${id}`, data);
  return response.data;
}

/**
 * Complete an activity
 * POST /api/crm/activities/{activity_id}/complete
 */
export async function completeActivity(id: string, data: CompleteActivity): Promise<APIResponse<Activity>> {
  const response = await apiClient.post(`${BASE_PATH}/activities/${id}/complete`, data);
  return response.data;
}

/**
 * Delete an activity
 * DELETE /api/crm/activities/{activity_id}
 */
export async function deleteActivity(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/activities/${id}`);
}

// ============================================================================
// Note API
// ============================================================================

/**
 * Create a new note
 * POST /api/crm/notes
 * 
 * Note: Exactly one of customer_id, lead_id, opportunity_id, or contact_id
 * must be provided. Private notes are only visible to the creator.
 */
export async function createNote(data: CreateNote): Promise<APIResponse<Note>> {
  const response = await apiClient.post(`${BASE_PATH}/notes`, data);
  return response.data;
}

/**
 * Get notes with filters
 * GET /api/crm/notes
 * 
 * Note: Private notes are filtered server-side based on the authenticated user.
 */
export async function getNotes(
  organizationId: string,
  filters?: NoteFilters
): Promise<APIResponse<PaginatedResponse<Note>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    customer_id: filters?.customer_id,
    lead_id: filters?.lead_id,
    opportunity_id: filters?.opportunity_id,
    contact_id: filters?.contact_id,
    pinned: filters?.pinned,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/notes`, { params: queryParams });
  return response.data;
}

/**
 * Get note by ID
 * GET /api/crm/notes/{note_id}
 * 
 * Note: Raises ForbiddenError if note is private and user is not the creator.
 */
export async function getNote(id: string): Promise<APIResponse<Note>> {
  const response = await apiClient.get(`${BASE_PATH}/notes/${id}`);
  return response.data;
}

/**
 * Update a note
 * PATCH /api/crm/notes/{note_id}
 * 
 * Note: Only the creator can update private notes.
 */
export async function updateNote(id: string, data: UpdateNote): Promise<APIResponse<Note>> {
  const response = await apiClient.patch(`${BASE_PATH}/notes/${id}`, data);
  return response.data;
}

/**
 * Delete a note
 * DELETE /api/crm/notes/{note_id}
 */
export async function deleteNote(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/notes/${id}`);
}

// ============================================================================
// Customer Group API
// ============================================================================

/**
 * Create a new customer group
 * POST /api/crm/groups
 */
export async function createGroup(data: CreateGroup): Promise<APIResponse<CustomerGroup>> {
  const response = await apiClient.post(`${BASE_PATH}/groups`, data);
  return response.data;
}

/**
 * Get customer groups with filters
 * GET /api/crm/groups
 * 
 * Note: Each group includes a customer_count (transient, not persisted).
 */
export async function getGroups(
  organizationId: string,
  filters?: GroupFilters
): Promise<APIResponse<PaginatedResponse<CustomerGroup>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    include_inactive: filters?.include_inactive ?? false,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/groups`, { params: queryParams });
  return response.data;
}

/**
 * Get customer group by ID
 * GET /api/crm/groups/{group_id}
 * 
 * Note: Includes customer_count (transient, not persisted).
 */
export async function getGroup(id: string): Promise<APIResponse<CustomerGroup>> {
  const response = await apiClient.get(`${BASE_PATH}/groups/${id}`);
  return response.data;
}

/**
 * Update a customer group
 * PATCH /api/crm/groups/{group_id}
 */
export async function updateGroup(id: string, data: UpdateGroup): Promise<APIResponse<CustomerGroup>> {
  const response = await apiClient.patch(`${BASE_PATH}/groups/${id}`, data);
  return response.data;
}

/**
 * Delete a customer group
 * DELETE /api/crm/groups/{group_id}
 */
export async function deleteGroup(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/groups/${id}`);
}

/**
 * Add customers to a group
 * POST /api/crm/groups/{group_id}/customers
 */
export async function addCustomersToGroup(
  groupId: string,
  data: CustomerGroupAdd
): Promise<APIResponse<{ added_count: number }>> {
  const response = await apiClient.post(`${BASE_PATH}/groups/${groupId}/customers`, data);
  return response.data;
}

/**
 * Remove customers from a group
 * DELETE /api/crm/groups/{group_id}/customers
 */
export async function removeCustomersFromGroup(
  groupId: string,
  customerIds: string[]
): Promise<APIResponse<{ removed_count: number }>> {
  const response = await apiClient.delete(`${BASE_PATH}/groups/${groupId}/customers`, {
    params: { customer_ids: customerIds },
  });
  return response.data;
}

// ============================================================================
// Customer Segment API
// ============================================================================

/**
 * Create a new customer segment
 * POST /api/crm/segments
 */
export async function createSegment(data: CreateSegment): Promise<APIResponse<CustomerSegment>> {
  const response = await apiClient.post(`${BASE_PATH}/segments`, data);
  return response.data;
}

/**
 * Get customer segments with filters
 * GET /api/crm/segments
 * 
 * Note: Each segment includes a customer_count (transient, recomputed on read).
 */
export async function getSegments(
  organizationId: string,
  filters?: SegmentFilters
): Promise<APIResponse<PaginatedResponse<CustomerSegment>>> {
  const queryParams = buildQueryParams({
    organization_id: organizationId,
    limit: filters?.limit ?? 100,
    offset: filters?.offset ?? 0,
    include_inactive: filters?.include_inactive ?? false,
  });
  
  const response = await apiClient.get(`${BASE_PATH}/segments`, { params: queryParams });
  return response.data;
}

/**
 * Get customer segment by ID
 * GET /api/crm/segments/{segment_id}
 * 
 * Note: Includes customer_count (transient, recomputed on read).
 */
export async function getSegment(id: string): Promise<APIResponse<CustomerSegment>> {
  const response = await apiClient.get(`${BASE_PATH}/segments/${id}`);
  return response.data;
}

/**
 * Update a customer segment
 * PATCH /api/crm/segments/{segment_id}
 */
export async function updateSegment(id: string, data: UpdateSegment): Promise<APIResponse<CustomerSegment>> {
  const response = await apiClient.patch(`${BASE_PATH}/segments/${id}`, data);
  return response.data;
}

/**
 * Delete a customer segment
 * DELETE /api/crm/segments/{segment_id}
 */
export async function deleteSegment(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/segments/${id}`);
}

// ============================================================================
// Pipeline API
// ============================================================================

/**
 * Get pipeline summary by stage
 * GET /api/crm/pipeline/summary
 * 
 * Returns aggregated pipeline data grouped by opportunity stage.
 */
export async function getPipelineSummary(
  organizationId: string
): Promise<APIResponse<PipelineStageSummary[]>> {
  const response = await apiClient.get(`${BASE_PATH}/pipeline/summary`, {
    params: { organization_id: organizationId },
  });
  return response.data;
}
