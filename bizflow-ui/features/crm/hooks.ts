// ============================================================
// FILE: features/crm/hooks.ts
// ============================================================

"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useToast } from "@/hooks/use-toast";
import * as api from "./api";
import { crmKeys } from "./constants";
import type {
  CustomerFilters,
  SupplierFilters,
  ContactFilters,
  LeadFilters,
  OpportunityFilters,
  CommunicationFilters,
  ActivityFilters,
  NoteFilters,
  GroupFilters,
  SegmentFilters,
} from "./api";
import type {
  Customer,
  Supplier,
  Contact,
  Lead,
  Opportunity,
  Communication,
  Activity,
  Note,
  CustomerGroup,
  CustomerSegment,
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
  APIResponse,
} from "./schemas";


// ============================================================================
// Types
// ============================================================================

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void;
  onError?: (error: Error, variables: TVariables) => void;
  onSettled?: (data: TData | undefined, error: Error | null, variables: TVariables) => void;
};

type ListQueryOptions = {
  enabled?: boolean;
  staleTime?: number;
  gcTime?: number;
};

// ============================================================================
// Query Configuration
// ============================================================================

const DEFAULT_STALE_TIME = 1000 * 60 * 5; // 5 minutes
const DEFAULT_GC_TIME = 1000 * 60 * 10; // 10 minutes
const SHORT_STALE_TIME = 1000 * 60 * 2; // 2 minutes
const SHORT_GC_TIME = 1000 * 60 * 5; // 5 minutes
const LONG_STALE_TIME = 1000 * 60 * 10; // 10 minutes
const LONG_GC_TIME = 1000 * 60 * 15; // 15 minutes

const RETRY_CONFIG = {
  maxRetries: 3,
  retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
};

// ============================================================================
// Customer Hooks
// ============================================================================

/**
 * Get customers with filters
 */
export function useCustomers(
  organizationId: string,
  filters?: CustomerFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.customers.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getCustomers(organizationId, filters)).data,
    enabled,
    staleTime: options?.staleTime ?? DEFAULT_STALE_TIME,
    gcTime: options?.gcTime ?? DEFAULT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

/**
 * Get customer by ID with relationships
 */
export function useCustomer(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.customers.detail(id),
    queryFn: async () => (await api.getCustomer(id)).data,
    enabled,
    staleTime: DEFAULT_STALE_TIME,
    gcTime: DEFAULT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

/**
 * Create a new customer
 */
export function useCreateCustomer(options?: MutationOptions<APIResponse<Customer>, CreateCustomer>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateCustomer) => api.createCustomer(data),
    onSuccess: (response, variables) => {
      const customer = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      queryClient.setQueryData(crmKeys.customers.detail(customer.id), response);
      toast.success("Customer created", `"${customer.display_name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create customer", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

/**
 * Update a customer
 */
export function useUpdateCustomer(
  options?: MutationOptions<APIResponse<Customer>, { id: string; data: UpdateCustomer }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateCustomer }) =>
      api.updateCustomer(id, data),
    onSuccess: (response, variables) => {
      const customer = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      queryClient.setQueryData(crmKeys.customers.detail(customer.id), response);
      toast.success("Customer updated", `"${customer.display_name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update customer", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

/**
 * Delete a customer (soft delete)
 */
export function useDeleteCustomer(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteCustomer(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.customers.detail(variables) });
      toast.success("Customer deleted", "Customer has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete customer", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Supplier Hooks
// ============================================================================

export function useSuppliers(
  organizationId: string,
  filters?: SupplierFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.suppliers.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getSuppliers(organizationId, filters)).data,
    enabled,
    staleTime: options?.staleTime ?? DEFAULT_STALE_TIME,
    gcTime: options?.gcTime ?? DEFAULT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useSupplier(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.suppliers.detail(id),
    queryFn: async () => (await api.getSupplier(id)).data,
    enabled,
    staleTime: DEFAULT_STALE_TIME,
    gcTime: DEFAULT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateSupplier(options?: MutationOptions<APIResponse<Supplier>, CreateSupplier>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateSupplier) => api.createSupplier(data),
    onSuccess: (response, variables) => {
      const supplier = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      queryClient.setQueryData(crmKeys.suppliers.detail(supplier.id), response);
      toast.success("Supplier created", `"${supplier.company_name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create supplier", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateSupplier(
  options?: MutationOptions<APIResponse<Supplier>, { id: string; data: UpdateSupplier }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateSupplier }) =>
      api.updateSupplier(id, data),
    onSuccess: (response, variables) => {
      const supplier = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      queryClient.setQueryData(crmKeys.suppliers.detail(supplier.id), response);
      toast.success("Supplier updated", `"${supplier.company_name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update supplier", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteSupplier(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteSupplier(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.suppliers.detail(variables) });
      toast.success("Supplier deleted", "Supplier has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete supplier", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Contact Hooks
// ============================================================================

export function useContacts(
  organizationId: string,
  filters?: ContactFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.contacts.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getContacts(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? DEFAULT_STALE_TIME,
    gcTime: options?.gcTime ?? DEFAULT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useContact(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.contacts.detail(id),
    queryFn: async () => (await api.getContact(id)).data,
    enabled,
    staleTime: DEFAULT_STALE_TIME,
    gcTime: DEFAULT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateContact(options?: MutationOptions<APIResponse<Contact>, CreateContact>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateContact) => api.createContact(data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      toast.success("Contact created", "Contact created successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create contact", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateContact(
  options?: MutationOptions<APIResponse<Contact>, { id: string; data: UpdateContact }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateContact }) =>
      api.updateContact(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      queryClient.setQueryData(crmKeys.contacts.detail(variables.id), response);
      toast.success("Contact updated", "Contact updated successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update contact", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteContact(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteContact(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.contacts.detail(variables) });
      toast.success("Contact deleted", "Contact has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete contact", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Lead Hooks
// ============================================================================

export function useLeads(
  organizationId: string,
  filters?: LeadFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.leads.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getLeads(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? DEFAULT_STALE_TIME,
    gcTime: options?.gcTime ?? DEFAULT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useLead(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.leads.detail(id),
    queryFn: async () => (await api.getLead(id)).data,
    enabled,
    staleTime: DEFAULT_STALE_TIME,
    gcTime: DEFAULT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateLead(options?: MutationOptions<APIResponse<Lead>, CreateLead>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateLead) => api.createLead(data),
    onSuccess: (response, variables) => {
      const lead = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      queryClient.setQueryData(crmKeys.leads.detail(lead.id), response);
      toast.success("Lead created", `"${lead.company_name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create lead", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateLead(
  options?: MutationOptions<APIResponse<Lead>, { id: string; data: UpdateLead }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateLead }) =>
      api.updateLead(id, data),
    onSuccess: (response, variables) => {
      const lead = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      queryClient.setQueryData(crmKeys.leads.detail(lead.id), response);
      toast.success("Lead updated", `"${lead.company_name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update lead", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useConvertLead(
  options?: MutationOptions<APIResponse<{ lead: Lead; customer: Customer }>, { id: string; data: LeadConvert }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: LeadConvert }) =>
      api.convertLead(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.detail(variables.id) });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      toast.success("Lead converted", "Lead converted to customer successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to convert lead", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteLead(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteLead(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.leads.detail(variables) });
      toast.success("Lead deleted", "Lead has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete lead", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Opportunity Hooks
// ============================================================================

export function useOpportunities(
  organizationId: string,
  filters?: OpportunityFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.opportunities.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getOpportunities(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? DEFAULT_STALE_TIME,
    gcTime: options?.gcTime ?? DEFAULT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useOpportunity(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.opportunities.detail(id),
    queryFn: async () => (await api.getOpportunity(id)).data,
    enabled,
    staleTime: DEFAULT_STALE_TIME,
    gcTime: DEFAULT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateOpportunity(options?: MutationOptions<APIResponse<Opportunity>, CreateOpportunity>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateOpportunity) => api.createOpportunity(data),
    onSuccess: (response, variables) => {
      const opportunity = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      queryClient.setQueryData(crmKeys.opportunities.detail(opportunity.id), response);
      toast.success("Opportunity created", `"${opportunity.name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create opportunity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateOpportunity(
  options?: MutationOptions<APIResponse<Opportunity>, { id: string; data: UpdateOpportunity }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateOpportunity }) =>
      api.updateOpportunity(id, data),
    onSuccess: (response, variables) => {
      const opportunity = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      queryClient.setQueryData(crmKeys.opportunities.detail(opportunity.id), response);
      toast.success("Opportunity updated", `"${opportunity.name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update opportunity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useWinOpportunity(
  options?: MutationOptions<APIResponse<Opportunity>, { id: string; data: WinOpportunity }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: WinOpportunity }) =>
      api.winOpportunity(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      queryClient.setQueryData(crmKeys.opportunities.detail(variables.id), response);
      toast.success("Opportunity won", "Opportunity marked as won");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to win opportunity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useLoseOpportunity(
  options?: MutationOptions<APIResponse<Opportunity>, { id: string; data: LoseOpportunity }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: LoseOpportunity }) =>
      api.loseOpportunity(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      queryClient.setQueryData(crmKeys.opportunities.detail(variables.id), response);
      toast.success("Opportunity lost", "Opportunity marked as lost");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to lose opportunity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteOpportunity(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteOpportunity(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.opportunities.detail(variables) });
      toast.success("Opportunity deleted", "Opportunity has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete opportunity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Communication Hooks
// ============================================================================

export function useCommunications(
  organizationId: string,
  filters?: CommunicationFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.communications.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getCommunications(organizationId, filters)).data,
    enabled,
    staleTime: options?.staleTime ?? SHORT_STALE_TIME,
    gcTime: options?.gcTime ?? SHORT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCommunication(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.communications.detail(id),
    queryFn: async () => (await api.getCommunication(id)).data,
    enabled,
    staleTime: SHORT_STALE_TIME,
    gcTime: SHORT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateCommunication(
  options?: MutationOptions<APIResponse<Communication>, CreateCommunication>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateCommunication) => api.createCommunication(data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.communications.lists() });
      toast.success("Communication created", "Communication created successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create communication", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Activity Hooks
// ============================================================================

export function useActivities(
  organizationId: string,
  filters?: ActivityFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.activities.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getActivities(organizationId, filters)).data,
    enabled,
    staleTime: options?.staleTime ?? SHORT_STALE_TIME,
    gcTime: options?.gcTime ?? SHORT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useActivity(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.activities.detail(id),
    queryFn: async () => (await api.getActivity(id)).data,
    enabled,
    staleTime: SHORT_STALE_TIME,
    gcTime: SHORT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateActivity(options?: MutationOptions<APIResponse<Activity>, CreateActivity>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateActivity) => api.createActivity(data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      toast.success("Activity created", "Activity created successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create activity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateActivity(
  options?: MutationOptions<APIResponse<Activity>, { id: string; data: UpdateActivity }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateActivity }) =>
      api.updateActivity(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      queryClient.setQueryData(crmKeys.activities.detail(variables.id), response);
      toast.success("Activity updated", "Activity updated successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update activity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useCompleteActivity(
  options?: MutationOptions<APIResponse<Activity>, { id: string; data: CompleteActivity }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CompleteActivity }) =>
      api.completeActivity(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      queryClient.setQueryData(crmKeys.activities.detail(variables.id), response);
      toast.success("Activity completed", "Activity marked as completed");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to complete activity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteActivity(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteActivity(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.activities.detail(variables) });
      toast.success("Activity deleted", "Activity has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete activity", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Note Hooks
// ============================================================================

export function useNotes(
  organizationId: string,
  filters?: NoteFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.notes.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getNotes(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? SHORT_STALE_TIME,
    gcTime: options?.gcTime ?? SHORT_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useNote(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.notes.detail(id),
    queryFn: async () => (await api.getNote(id)).data,
    enabled,
    staleTime: SHORT_STALE_TIME,
    gcTime: SHORT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateNote(options?: MutationOptions<APIResponse<Note>, CreateNote>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateNote) => api.createNote(data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      toast.success("Note created", "Note created successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create note", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateNote(
  options?: MutationOptions<APIResponse<Note>, { id: string; data: UpdateNote }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateNote }) =>
      api.updateNote(id, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      queryClient.setQueryData(crmKeys.notes.detail(variables.id), response);
      toast.success("Note updated", "Note updated successfully");
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update note", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteNote(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteNote(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.notes.detail(variables) });
      toast.success("Note deleted", "Note has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete note", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Customer Group Hooks
// ============================================================================

export function useGroups(
  organizationId: string,
  filters?: GroupFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.groups.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getGroups(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? LONG_STALE_TIME,
    gcTime: options?.gcTime ?? LONG_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useGroup(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.groups.detail(id),
    queryFn: async () => (await api.getGroup(id)).data,
    enabled,
    staleTime: LONG_STALE_TIME,
    gcTime: LONG_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateGroup(options?: MutationOptions<APIResponse<CustomerGroup>, CreateGroup>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateGroup) => api.createGroup(data),
    onSuccess: (response, variables) => {
      const group = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      queryClient.setQueryData(crmKeys.groups.detail(group.id), response);
      toast.success("Group created", `"${group.name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create group", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateGroup(
  options?: MutationOptions<APIResponse<CustomerGroup>, { id: string; data: UpdateGroup }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateGroup }) =>
      api.updateGroup(id, data),
    onSuccess: (response, variables) => {
      const group = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      queryClient.setQueryData(crmKeys.groups.detail(group.id), response);
      toast.success("Group updated", `"${group.name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update group", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteGroup(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteGroup(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.groups.detail(variables) });
      toast.success("Group deleted", "Group has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete group", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useAddCustomersToGroup(
  options?: MutationOptions<APIResponse<{ added_count: number }>, { groupId: string; data: CustomerGroupAdd }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ groupId, data }: { groupId: string; data: CustomerGroupAdd }) =>
      api.addCustomersToGroup(groupId, data),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.detail(variables.groupId) });
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Customers added", `${response.data.added_count} customers added to group`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to add customers", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useRemoveCustomersFromGroup(
  options?: MutationOptions<APIResponse<{ removed_count: number }>, { groupId: string; customerIds: string[] }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ groupId, customerIds }: { groupId: string; customerIds: string[] }) =>
      api.removeCustomersFromGroup(groupId, customerIds),
    onSuccess: (response, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.detail(variables.groupId) });
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Customers removed", `${response.data.removed_count} customers removed from group`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to remove customers", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Customer Segment Hooks
// ============================================================================

export function useSegments(
  organizationId: string,
  filters?: SegmentFilters,
  options?: ListQueryOptions
) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.segments.list(organizationId, filters as Record<string, unknown> | undefined),
    queryFn: async () => (await api.getSegments(organizationId, filters as Record<string, unknown> | undefined)).data,
    enabled,
    staleTime: options?.staleTime ?? LONG_STALE_TIME,
    gcTime: options?.gcTime ?? LONG_GC_TIME,
    retry: RETRY_CONFIG.maxRetries,
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useSegment(id: string, options?: { enabled?: boolean }) {
  const enabled = !!id && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.segments.detail(id),
    queryFn: async () => (await api.getSegment(id)).data,
    enabled,
    staleTime: LONG_STALE_TIME,
    gcTime: LONG_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("404")) return false;
      return failureCount < 2;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}

export function useCreateSegment(options?: MutationOptions<APIResponse<CustomerSegment>, CreateSegment>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: CreateSegment) => api.createSegment(data),
    onSuccess: (response, variables) => {
      const segment = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      queryClient.setQueryData(crmKeys.segments.detail(segment.id), response);
      toast.success("Segment created", `"${segment.name}" created successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to create segment", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useUpdateSegment(
  options?: MutationOptions<APIResponse<CustomerSegment>, { id: string; data: UpdateSegment }>
) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateSegment }) =>
      api.updateSegment(id, data),
    onSuccess: (response, variables) => {
      const segment = response.data;
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      queryClient.setQueryData(crmKeys.segments.detail(segment.id), response);
      toast.success("Segment updated", `"${segment.name}" updated successfully`);
      options?.onSuccess?.(response, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to update segment", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

export function useDeleteSegment(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => api.deleteSegment(id),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      queryClient.removeQueries({ queryKey: crmKeys.segments.detail(variables) });
      toast.success("Segment deleted", "Segment has been deleted");
      options?.onSuccess?.(data, variables);
    },
    onError: (error, variables) => {
      toast.error("Failed to delete segment", error);
      options?.onError?.(error, variables);
    },
    onSettled: options?.onSettled,
    retry: 1,
  });
}

// ============================================================================
// Pipeline Summary Hook
// ============================================================================

export function usePipelineSummary(organizationId: string, options?: { enabled?: boolean }) {
  const enabled = !!organizationId && (options?.enabled ?? true);

  return useQuery({
    queryKey: crmKeys.pipeline.summary(organizationId),
    queryFn: async () => (await api.getPipelineSummary(organizationId)).data,
    enabled,
    staleTime: SHORT_STALE_TIME,
    gcTime: SHORT_GC_TIME,
    retry: (failureCount, error) => {
      if (error instanceof Error && error.message.includes("401")) return false;
      if (error instanceof Error && error.message.includes("403")) return false;
      return failureCount < 3;
    },
    retryDelay: RETRY_CONFIG.retryDelay,
  });
}