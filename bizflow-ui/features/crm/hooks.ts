// hooks.ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useToast } from "@/hooks";
import * as api from "./api";
import { crmKeys } from "./constants";
import type {
  GetCustomersParams,
  GetSuppliersParams,
  GetContactsParams,
  GetLeadsParams,
  GetOpportunitiesParams,
  GetCommunicationsParams,
  GetActivitiesParams,
  GetNotesParams,
  GetCustomerGroupsParams,
  GetCustomerSegmentsParams,
} from "./api";
import type {
  CreateCustomerFormValues,
  UpdateCustomerFormValues,
  CreateSupplierFormValues,
  UpdateSupplierFormValues,
  CreateContactFormValues,
  UpdateContactFormValues,
  CreateLeadFormValues,
  UpdateLeadFormValues,
  CreateOpportunityFormValues,
  UpdateOpportunityFormValues,
  CreateCommunicationFormValues,
  CreateActivityFormValues,
  UpdateActivityFormValues,
  CreateNoteFormValues,
  UpdateNoteFormValues,
  CreateGroupFormValues,
  UpdateGroupFormValues,
  CreateSegmentFormValues,
  UpdateSegmentFormValues,
} from "./schemas";

// ============================================================================
// Customer Hooks
// ============================================================================

export function useCustomers(params: GetCustomersParams) {
  return useQuery({
    queryKey: crmKeys.customers.list(params),
    queryFn: () => api.getCustomers(params),
    enabled: !!params.organizationId,
  });
}

export function useCustomer(id: string) {
  return useQuery({
    queryKey: crmKeys.customers.detail(id),
    queryFn: () => api.getCustomer(id),
    enabled: !!id,
  });
}

export function useCreateCustomer() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateCustomerFormValues) => api.createCustomer(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      toast.success("Customer created", `Customer "${data.display_name}" has been created`);
    },
    onError: (error: Error) => toast.error("Failed to create customer", error.message),
  });
}

export function useUpdateCustomer() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateCustomerFormValues }) =>
      api.updateCustomer(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.detail(data.id) });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      toast.success("Customer updated", `Customer "${data.display_name}" has been updated`);
    },
    onError: (error: Error) => toast.error("Failed to update customer", error.message),
  });
}

export function useDeleteCustomer() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteCustomer(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      toast.success("Customer deleted", "Customer has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete customer", error.message),
  });
}

// ============================================================================
// Supplier Hooks
// ============================================================================

export function useSuppliers(params: GetSuppliersParams) {
  return useQuery({
    queryKey: crmKeys.suppliers.list(params),
    queryFn: () => api.getSuppliers(params),
    enabled: !!params.organizationId,
  });
}

export function useSupplier(id: string) {
  return useQuery({
    queryKey: crmKeys.suppliers.detail(id),
    queryFn: () => api.getSupplier(id),
    enabled: !!id,
  });
}

export function useCreateSupplier() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateSupplierFormValues) => api.createSupplier(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      toast.success("Supplier created", `Supplier "${data.company_name}" has been created`);
    },
    onError: (error: Error) => toast.error("Failed to create supplier", error.message),
  });
}

export function useUpdateSupplier() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateSupplierFormValues }) =>
      api.updateSupplier(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      toast.success("Supplier updated", `Supplier "${data.company_name}" has been updated`);
    },
    onError: (error: Error) => toast.error("Failed to update supplier", error.message),
  });
}

export function useDeleteSupplier() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteSupplier(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.lists() });
      toast.success("Supplier deleted", "Supplier has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete supplier", error.message),
  });
}

// ============================================================================
// Contact Hooks
// ============================================================================

export function useContacts(params: GetContactsParams) {
  return useQuery({
    queryKey: crmKeys.contacts.list(params),
    queryFn: () => api.getContacts(params),
    enabled: !!params.organizationId,
  });
}

export function useContact(id: string) {
  return useQuery({
    queryKey: crmKeys.contacts.detail(id),
    queryFn: () => api.getContact(id),
    enabled: !!id,
  });
}

export function useCreateContact() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateContactFormValues) => api.createContact(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.all });
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.all });
      toast.success("Contact created", "Contact has been created");
    },
    onError: (error: Error) => toast.error("Failed to create contact", error.message),
  });
}

export function useUpdateContact() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateContactFormValues }) =>
      api.updateContact(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.all });
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.all });
      toast.success("Contact updated", "Contact has been updated");
    },
    onError: (error: Error) => toast.error("Failed to update contact", error.message),
  });
}

export function useDeleteContact() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteContact(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.contacts.lists() });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.all });
      queryClient.invalidateQueries({ queryKey: crmKeys.suppliers.all });
      toast.success("Contact deleted", "Contact has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete contact", error.message),
  });
}

// ============================================================================
// Lead Hooks
// ============================================================================

export function useLeads(params: GetLeadsParams) {
  return useQuery({
    queryKey: crmKeys.leads.list(params),
    queryFn: () => api.getLeads(params),
    enabled: !!params.organizationId,
  });
}

export function useLead(id: string) {
  return useQuery({
    queryKey: crmKeys.leads.detail(id),
    queryFn: () => api.getLead(id),
    enabled: !!id,
  });
}

export function useCreateLead() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateLeadFormValues) => api.createLead(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      toast.success("Lead created", `Lead "${data.company_name}" has been created`);
    },
    onError: (error: Error) => toast.error("Failed to create lead", error.message),
  });
}

export function useUpdateLead() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateLeadFormValues }) =>
      api.updateLead(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      toast.success("Lead updated", `Lead "${data.company_name}" has been updated`);
    },
    onError: (error: Error) => toast.error("Failed to update lead", error.message),
  });
}

export function useConvertLead() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, customerData }: { id: string; customerData: CreateCustomerFormValues }) =>
      api.convertLead(id, customerData),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      queryClient.invalidateQueries({ queryKey: crmKeys.customers.lists() });
      toast.success("Lead converted", "Lead has been converted to a customer");
    },
    onError: (error: Error) => toast.error("Failed to convert lead", error.message),
  });
}

export function useDeleteLead() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteLead(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.leads.lists() });
      toast.success("Lead deleted", "Lead has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete lead", error.message),
  });
}

// ============================================================================
// Opportunity Hooks
// ============================================================================

export function useOpportunities(params: GetOpportunitiesParams) {
  return useQuery({
    queryKey: crmKeys.opportunities.list(params),
    queryFn: () => api.getOpportunities(params),
    enabled: !!params.organizationId,
  });
}

export function useOpportunity(id: string) {
  return useQuery({
    queryKey: crmKeys.opportunities.detail(id),
    queryFn: () => api.getOpportunity(id),
    enabled: !!id,
  });
}

export function useCreateOpportunity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateOpportunityFormValues) => api.createOpportunity(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      toast.success("Opportunity created", `Opportunity "${data.name}" has been created`);
    },
    onError: (error: Error) => toast.error("Failed to create opportunity", error.message),
  });
}

export function useUpdateOpportunity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateOpportunityFormValues }) =>
      api.updateOpportunity(id, data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      toast.success("Opportunity updated", `Opportunity "${data.name}" has been updated`);
    },
    onError: (error: Error) => toast.error("Failed to update opportunity", error.message),
  });
}

export function useWinOpportunity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, actualCloseDate }: { id: string; actualCloseDate?: string }) =>
      api.winOpportunity(id, actualCloseDate),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      toast.success("Opportunity won", "Opportunity has been marked as won");
    },
    onError: (error: Error) => toast.error("Failed to mark opportunity as won", error.message),
  });
}

export function useLoseOpportunity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, lossReason, actualCloseDate }: { id: string; lossReason: string; actualCloseDate?: string }) =>
      api.loseOpportunity(id, lossReason, actualCloseDate),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      toast.success("Opportunity lost", "Opportunity has been marked as lost");
    },
    onError: (error: Error) => toast.error("Failed to mark opportunity as lost", error.message),
  });
}

export function useDeleteOpportunity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteOpportunity(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.opportunities.lists() });
      toast.success("Opportunity deleted", "Opportunity has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete opportunity", error.message),
  });
}

// ============================================================================
// Communication Hooks
// ============================================================================

export function useCommunications(params: GetCommunicationsParams) {
  return useQuery({
    queryKey: crmKeys.communications.list(params),
    queryFn: () => api.getCommunications(params),
    enabled: !!params.organizationId,
  });
}

export function useCommunication(id: string) {
  return useQuery({
    queryKey: crmKeys.communications.detail(id),
    queryFn: () => api.getCommunication(id),
    enabled: !!id,
  });
}

export function useCreateCommunication() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateCommunicationFormValues) => api.createCommunication(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.communications.lists() });
      toast.success("Communication created", "Communication has been created");
    },
    onError: (error: Error) => toast.error("Failed to create communication", error.message),
  });
}

// ============================================================================
// Activity Hooks
// ============================================================================

export function useActivities(params: GetActivitiesParams) {
  return useQuery({
    queryKey: crmKeys.activities.list(params),
    queryFn: () => api.getActivities(params),
    enabled: !!params.organizationId,
  });
}

export function useActivity(id: string) {
  return useQuery({
    queryKey: crmKeys.activities.detail(id),
    queryFn: () => api.getActivity(id),
    enabled: !!id,
  });
}

export function useCreateActivity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateActivityFormValues) => api.createActivity(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      toast.success("Activity created", "Activity has been created");
    },
    onError: (error: Error) => toast.error("Failed to create activity", error.message),
  });
}

export function useUpdateActivity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateActivityFormValues }) =>
      api.updateActivity(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      toast.success("Activity updated", "Activity has been updated");
    },
    onError: (error: Error) => toast.error("Failed to update activity", error.message),
  });
}

export function useCompleteActivity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, completedAt }: { id: string; completedAt?: string }) =>
      api.completeActivity(id, completedAt),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      toast.success("Activity completed", "Activity has been marked as completed");
    },
    onError: (error: Error) => toast.error("Failed to complete activity", error.message),
  });
}

export function useDeleteActivity() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteActivity(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.activities.lists() });
      toast.success("Activity deleted", "Activity has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete activity", error.message),
  });
}

// ============================================================================
// Note Hooks
// ============================================================================

export function useNotes(params: GetNotesParams) {
  return useQuery({
    queryKey: crmKeys.notes.list(params),
    queryFn: () => api.getNotes(params),
    enabled: !!params.organizationId,
  });
}

export function useNote(id: string) {
  return useQuery({
    queryKey: crmKeys.notes.detail(id),
    queryFn: () => api.getNote(id),
    enabled: !!id,
  });
}

export function useCreateNote() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateNoteFormValues) => api.createNote(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      toast.success("Note created", "Note has been created");
    },
    onError: (error: Error) => toast.error("Failed to create note", error.message),
  });
}

export function useUpdateNote() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateNoteFormValues }) =>
      api.updateNote(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      toast.success("Note updated", "Note has been updated");
    },
    onError: (error: Error) => toast.error("Failed to update note", error.message),
  });
}

export function useDeleteNote() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteNote(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.notes.lists() });
      toast.success("Note deleted", "Note has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete note", error.message),
  });
}

// ============================================================================
// Customer Group Hooks
// ============================================================================

export function useGroups(params: GetCustomerGroupsParams) {
  return useQuery({
    queryKey: crmKeys.groups.list(params),
    queryFn: () => api.getGroups(params),
    enabled: !!params.organizationId,
  });
}

export function useGroup(id: string) {
  return useQuery({
    queryKey: crmKeys.groups.detail(id),
    queryFn: () => api.getGroup(id),
    enabled: !!id,
  });
}

export function useCreateGroup() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateGroupFormValues) => api.createGroup(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Group created", "Customer group has been created");
    },
    onError: (error: Error) => toast.error("Failed to create group", error.message),
  });
}

export function useUpdateGroup() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateGroupFormValues }) =>
      api.updateGroup(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Group updated", "Customer group has been updated");
    },
    onError: (error: Error) => toast.error("Failed to update group", error.message),
  });
}

export function useDeleteGroup() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteGroup(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Group deleted", "Customer group has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete group", error.message),
  });
}

export function useAddCustomersToGroup() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ groupId, customerIds }: { groupId: string; customerIds: string[] }) =>
      api.addCustomersToGroup(groupId, customerIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Customers added", "Customers have been added to the group");
    },
    onError: (error: Error) => toast.error("Failed to add customers to group", error.message),
  });
}

export function useRemoveCustomersFromGroup() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ groupId, customerIds }: { groupId: string; customerIds: string[] }) =>
      api.removeCustomersFromGroup(groupId, customerIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.groups.lists() });
      toast.success("Customers removed", "Customers have been removed from the group");
    },
    onError: (error: Error) => toast.error("Failed to remove customers from group", error.message),
  });
}

// ============================================================================
// Customer Segment Hooks
// ============================================================================

export function useSegments(params: GetCustomerSegmentsParams) {
  return useQuery({
    queryKey: crmKeys.segments.list(params),
    queryFn: () => api.getSegments(params),
    enabled: !!params.organizationId,
  });
}

export function useSegment(id: string) {
  return useQuery({
    queryKey: crmKeys.segments.detail(id),
    queryFn: () => api.getSegment(id),
    enabled: !!id,
  });
}

export function useCreateSegment() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (data: CreateSegmentFormValues) => api.createSegment(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      toast.success("Segment created", "Customer segment has been created");
    },
    onError: (error: Error) => toast.error("Failed to create segment", error.message),
  });
}

export function useUpdateSegment() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateSegmentFormValues }) =>
      api.updateSegment(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      toast.success("Segment updated", "Customer segment has been updated");
    },
    onError: (error: Error) => toast.error("Failed to update segment", error.message),
  });
}

export function useDeleteSegment() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (id: string) => api.deleteSegment(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: crmKeys.segments.lists() });
      toast.success("Segment deleted", "Customer segment has been deleted");
    },
    onError: (error: Error) => toast.error("Failed to delete segment", error.message),
  });
}

// ============================================================================
// Pipeline Summary Hook
// ============================================================================

export function usePipelineSummary(organizationId: string) {
  return useQuery({
    queryKey: crmKeys.pipeline.summary(organizationId),
    queryFn: () => api.getPipelineSummary(organizationId),
    enabled: !!organizationId,
  });
}