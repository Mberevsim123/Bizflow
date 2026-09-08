// ============================================================
// FILE: features/crm/schemas.ts
// ============================================================

import { z } from "zod";

// ============================================================================
// Type Definitions for Validation Rules
// ============================================================================

/** Common validation messages */
const VALIDATION_MESSAGES = {
  required: (field: string) => `${field} is required`,
  invalidEmail: "Invalid email address format",
  invalidUrl: "Invalid URL format",
  invalidUuid: "Invalid ID format",
  positive: "Must be a positive number",
  min: (field: string, min: number) => `${field} must be at least ${min}`,
  max: (field: string, max: number) => `${field} must be at most ${max}`,
  minLength: (field: string, min: number) => `${field} must be at least ${min} characters`,
  maxLength: (field: string, max: number) => `${field} must be at most ${max} characters`,
};

// ============================================================================
// Enums (Matching Backend EXACTLY - UPPERCASE)
// ============================================================================

export const CustomerTypeEnum = z.enum(["BUSINESS", "INDIVIDUAL"]);

export const CustomerStatusEnum = z.enum(["ACTIVE", "INACTIVE", "SUSPENDED"]);

export const PaymentTermsEnum = z.enum([
  "NET_15", "NET_30", "NET_45", "NET_60", "NET_90", "COD", "PREPAID"
]);

export const LeadStatusEnum = z.enum([
  "NEW", "CONTACTED", "QUALIFIED", "UNQUALIFIED", "NEGOTIATING", "CONVERTED"
]);

export const LeadSourceEnum = z.enum([
  "WEBSITE", "REFERRAL", "SOCIAL_MEDIA", "EVENT", "EMAIL", "COLD_CALL", "PARTNER", "OTHER"
]);

export const OpportunityStageEnum = z.enum([
  "PROSPECTING", "QUALIFICATION", "NEEDS_ANALYSIS", "VALUE_PROPOSITION",
  "DECISION_MAKERS", "PROPOSAL", "NEGOTIATION", "CLOSED_WON", "CLOSED_LOST"
]);

export const CommunicationTypeEnum = z.enum([
  "EMAIL", "PHONE", "MEETING", "CHAT", "NOTE", "LETTER", "SMS"
]);

export const CommunicationDirectionEnum = z.enum(["INBOUND", "OUTBOUND"]);

export const ActivityTypeEnum = z.enum([
  "CALL", "MEETING", "TASK", "EMAIL", "DEMO", "FOLLOWUP", "OTHER"
]);

export const ActivityStatusEnum = z.enum([
  "PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED", "DEFERRED"
]);

export const ActivityPriorityEnum = z.enum(["low", "medium", "high", "urgent"]);

// ============================================================================
// Helper Functions
// ============================================================================

const metadata = () => z.record(z.unknown()).nullable().optional();

const uuid = () => z.string().uuid(VALIDATION_MESSAGES.invalidUuid);

const datetime = (required = true) => 
  required 
    ? z.string().datetime({ offset: true })
    : z.string().datetime({ offset: true }).nullable().optional();

const email = (required = false) => 
  required
    ? z.string().email(VALIDATION_MESSAGES.invalidEmail)
    : z.string().email(VALIDATION_MESSAGES.invalidEmail).nullable().optional();

const url = (required = false) =>
  required
    ? z.string().url(VALIDATION_MESSAGES.invalidUrl)
    : z.string().url(VALIDATION_MESSAGES.invalidUrl).nullable().optional();

const positiveNumber = (required = false) =>
  required
    ? z.number().positive(VALIDATION_MESSAGES.positive)
    : z.number().positive(VALIDATION_MESSAGES.positive).nullable().optional();

// ============================================================================
// Base Entity Schema
// ============================================================================

export const baseEntitySchema = z.object({
  id: uuid(),
  organization_id: uuid(),
  metadata_: metadata(),
  created_at: datetime(),
  updated_at: datetime(),
}).strict();

// ============================================================================
// Customer Schemas
// ============================================================================

export const customerSchema = baseEntitySchema.extend({
  customer_type: CustomerTypeEnum,
  display_name: z.string().min(1, VALIDATION_MESSAGES.required("Display name")),
  company_name: z.string().nullable().optional(),
  email: email(false),
  phone: z.string().nullable().optional(),
  website: url(false),
  industry: z.string().nullable().optional(),
  employee_count: z.number().int().min(0, VALIDATION_MESSAGES.min("Employee count", 0)).nullable().optional(),
  annual_revenue: positiveNumber(false),
  status: CustomerStatusEnum,
  payment_terms: PaymentTermsEnum.nullable().optional(),
  credit_limit: positiveNumber(false),
  credit_balance: z.number().default(0),
  address_line1: z.string().nullable().optional(),
  address_line2: z.string().nullable().optional(),
  city: z.string().nullable().optional(),
  state: z.string().nullable().optional(),
  country: z.string().nullable().optional(),
  postal_code: z.string().nullable().optional(),
  billing_address: z.record(z.unknown()).nullable().optional(),
  shipping_address: z.record(z.unknown()).nullable().optional(),
  deleted_at: datetime(false),
}).strict();

// ============================================================================
// Customer Request Schemas
// ============================================================================

export const createCustomerSchema = z.object({
  customer_type: CustomerTypeEnum.default("BUSINESS"),
  display_name: z.string().min(1, VALIDATION_MESSAGES.required("Display name")),
  company_name: z.string().nullable().optional(),
  email: email(false),
  phone: z.string().nullable().optional(),
  website: url(false),
  industry: z.string().nullable().optional(),
  employee_count: z.number().int().min(0, VALIDATION_MESSAGES.min("Employee count", 0)).nullable().optional(),
  annual_revenue: positiveNumber(false),
  status: CustomerStatusEnum.default("ACTIVE"),
  payment_terms: PaymentTermsEnum.nullable().optional(),
  credit_limit: positiveNumber(false),
  address_line1: z.string().nullable().optional(),
  address_line2: z.string().nullable().optional(),
  city: z.string().nullable().optional(),
  state: z.string().nullable().optional(),
  country: z.string().nullable().optional(),
  postal_code: z.string().nullable().optional(),
  billing_address: z.record(z.unknown()).nullable().optional(),
  shipping_address: z.record(z.unknown()).nullable().optional(),
  metadata_: metadata(),
}).strict();

export const updateCustomerSchema = createCustomerSchema.partial().strict();

// ============================================================================
// Supplier Schemas
// ============================================================================

export const supplierSchema = baseEntitySchema.extend({
  company_name: z.string().min(1, VALIDATION_MESSAGES.required("Company name")),
  display_name: z.string().min(1, VALIDATION_MESSAGES.required("Display name")),
  email: email(false),
  phone: z.string().nullable().optional(),
  website: url(false),
  industry: z.string().nullable().optional(),
  status: CustomerStatusEnum,
  payment_terms: PaymentTermsEnum.nullable().optional(),
  lead_time_days: z.number().int().min(0, VALIDATION_MESSAGES.min("Lead time", 0)).nullable().optional(),
  address_line1: z.string().nullable().optional(),
  address_line2: z.string().nullable().optional(),
  city: z.string().nullable().optional(),
  state: z.string().nullable().optional(),
  country: z.string().nullable().optional(),
  postal_code: z.string().nullable().optional(),
  deleted_at: datetime(false),
}).strict();

export const createSupplierSchema = z.object({
  company_name: z.string().min(1, VALIDATION_MESSAGES.required("Company name")),
  display_name: z.string().nullable().optional(),
  email: email(false),
  phone: z.string().nullable().optional(),
  website: url(false),
  industry: z.string().nullable().optional(),
  status: CustomerStatusEnum.default("ACTIVE"),
  payment_terms: PaymentTermsEnum.nullable().optional(),
  lead_time_days: z.number().int().min(0, VALIDATION_MESSAGES.min("Lead time", 0)).nullable().optional(),
  address_line1: z.string().nullable().optional(),
  address_line2: z.string().nullable().optional(),
  city: z.string().nullable().optional(),
  state: z.string().nullable().optional(),
  country: z.string().nullable().optional(),
  postal_code: z.string().nullable().optional(),
  metadata_: metadata(),
}).strict();

export const updateSupplierSchema = createSupplierSchema.partial().strict();

// ============================================================================
// Contact Schemas
// ============================================================================

export const contactSchema = baseEntitySchema.extend({
  customer_id: uuid().nullable().optional(),
  supplier_id: uuid().nullable().optional(),
  first_name: z.string().min(1, VALIDATION_MESSAGES.required("First name")),
  last_name: z.string().min(1, VALIDATION_MESSAGES.required("Last name")),
  email: email(false),
  phone: z.string().nullable().optional(),
  mobile: z.string().nullable().optional(),
  job_title: z.string().nullable().optional(),
  department: z.string().nullable().optional(),
  is_primary: z.boolean().default(false),
  is_active: z.boolean().default(true),
  preferred_contact_method: z.string().nullable().optional(),
  notes: z.string().nullable().optional(),
}).strict();

// Base contact object without refine for update
const contactBaseSchema = z.object({
  customer_id: uuid().nullable().optional(),
  supplier_id: uuid().nullable().optional(),
  first_name: z.string().min(1, VALIDATION_MESSAGES.required("First name")),
  last_name: z.string().min(1, VALIDATION_MESSAGES.required("Last name")),
  email: email(false),
  phone: z.string().nullable().optional(),
  mobile: z.string().nullable().optional(),
  job_title: z.string().nullable().optional(),
  department: z.string().nullable().optional(),
  is_primary: z.boolean().default(false),
  is_active: z.boolean().default(true),
  preferred_contact_method: z.string().nullable().optional(),
  notes: z.string().nullable().optional(),
  metadata_: metadata(),
}).strict();

export const createContactSchema = contactBaseSchema.refine(
  (data) => Boolean(data.customer_id) !== Boolean(data.supplier_id),
  {
    message: "Exactly one of customer_id or supplier_id must be provided",
    path: ["customer_id"],
  }
);

export const updateContactSchema = contactBaseSchema.partial();

// ============================================================================
// Lead Schemas
// ============================================================================

export const leadSchema = baseEntitySchema.extend({
  assigned_to: uuid().nullable().optional(),
  company_name: z.string().min(1, VALIDATION_MESSAGES.required("Company name")),
  contact_name: z.string().min(1, VALIDATION_MESSAGES.required("Contact name")),
  email: email(false),
  phone: z.string().nullable().optional(),
  source: LeadSourceEnum,
  status: LeadStatusEnum,
  score: z.number().int().min(0, VALIDATION_MESSAGES.min("Score", 0)).max(100, VALIDATION_MESSAGES.max("Score", 100)),
  industry: z.string().nullable().optional(),
  company_size: z.string().nullable().optional(),
  notes: z.string().nullable().optional(),
  converted_at: datetime(false),
  converted_customer_id: uuid().nullable().optional(),
}).strict();

// Base lead object without refine for update
const leadBaseSchema = z.object({
  assigned_to: uuid().nullable().optional(),
  company_name: z.string().min(1, VALIDATION_MESSAGES.required("Company name")),
  contact_name: z.string().min(1, VALIDATION_MESSAGES.required("Contact name")),
  email: email(false),
  phone: z.string().nullable().optional(),
  source: LeadSourceEnum.default("OTHER"),
  status: LeadStatusEnum.default("NEW"),
  score: z.number().int().min(0, VALIDATION_MESSAGES.min("Score", 0)).max(100, VALIDATION_MESSAGES.max("Score", 100)).default(0),
  industry: z.string().nullable().optional(),
  company_size: z.string().nullable().optional(),
  notes: z.string().nullable().optional(),
  metadata_: metadata(),
}).strict();

export const createLeadSchema = leadBaseSchema.refine(
  (data) => data.status !== "CONVERTED",
  {
    message: "A lead cannot be created with status CONVERTED; use the convert endpoint instead",
    path: ["status"],
  }
);

// For update, we need a separate base without required fields
const leadUpdateBaseSchema = z.object({
  assigned_to: uuid().nullable().optional(),
  company_name: z.string().nullable().optional(),
  contact_name: z.string().nullable().optional(),
  email: email(false),
  phone: z.string().nullable().optional(),
  source: LeadSourceEnum.optional(),
  status: LeadStatusEnum.optional(),
  score: z.number().int().min(0, VALIDATION_MESSAGES.min("Score", 0)).max(100, VALIDATION_MESSAGES.max("Score", 100)).optional(),
  industry: z.string().nullable().optional(),
  company_size: z.string().nullable().optional(),
  notes: z.string().nullable().optional(),
  metadata_: metadata(),
}).strict();

export const updateLeadSchema = leadUpdateBaseSchema.refine(
  (data) => data.status !== "CONVERTED",
  {
    message: "status cannot be set to CONVERTED directly; use the convert endpoint instead",
    path: ["status"],
  }
);

// ============================================================================
// Lead Convert Schema
// ============================================================================

export const leadConvertSchema = z.object({
  customer_data: createCustomerSchema,
}).strict();

// ============================================================================
// Opportunity Schemas
// ============================================================================

export const opportunitySchema = baseEntitySchema.extend({
  customer_id: uuid().nullable().optional(),
  assigned_to: uuid().nullable().optional(),
  name: z.string().min(1, VALIDATION_MESSAGES.required("Opportunity name")),
  description: z.string().nullable().optional(),
  stage: OpportunityStageEnum,
  value: positiveNumber(false),
  probability: z.number().min(0, VALIDATION_MESSAGES.min("Probability", 0)).max(100, VALIDATION_MESSAGES.max("Probability", 100)),
  expected_close_date: datetime(false),
  actual_close_date: datetime(false),
  won_at: datetime(false),
  lost_at: datetime(false),
  loss_reason: z.string().nullable().optional(),
}).strict();

export const createOpportunitySchema = z.object({
  customer_id: uuid().nullable().optional(),
  assigned_to: uuid().nullable().optional(),
  name: z.string().min(1, VALIDATION_MESSAGES.required("Opportunity name")),
  description: z.string().nullable().optional(),
  stage: OpportunityStageEnum.default("PROSPECTING"),
  value: positiveNumber(false),
  probability: z.number().int().min(0, VALIDATION_MESSAGES.min("Probability", 0)).max(100, VALIDATION_MESSAGES.max("Probability", 100)).default(0),
  expected_close_date: datetime(false),
  metadata_: metadata(),
}).strict();

export const updateOpportunitySchema = createOpportunitySchema.partial().extend({
  loss_reason: z.string().nullable().optional(),
}).strict();

export const winOpportunitySchema = z.object({
  actual_close_date: datetime(false),
}).strict();

export const loseOpportunitySchema = z.object({
  loss_reason: z.string().min(1, VALIDATION_MESSAGES.required("Loss reason")),
  actual_close_date: datetime(false),
}).strict();

// ============================================================================
// Communication Schemas
// ============================================================================

export const communicationSchema = baseEntitySchema.extend({
  customer_id: uuid().nullable().optional(),
  supplier_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  contact_id: uuid().nullable().optional(),
  created_by: uuid().nullable().optional(),
  communication_type: CommunicationTypeEnum,
  direction: CommunicationDirectionEnum,
  subject: z.string().nullable().optional(),
  content: z.string().nullable().optional(),
  scheduled_at: datetime(false),
  occurred_at: datetime(false),
  duration: z.number().int().min(0, VALIDATION_MESSAGES.min("Duration", 0)).nullable().optional(),
}).strict();

// Base communication object without refine
const communicationBaseSchema = z.object({
  customer_id: uuid().nullable().optional(),
  supplier_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  contact_id: uuid().nullable().optional(),
  communication_type: CommunicationTypeEnum,
  direction: CommunicationDirectionEnum.default("OUTBOUND"),
  subject: z.string().nullable().optional(),
  content: z.string().nullable().optional(),
  scheduled_at: datetime(false),
  occurred_at: datetime(false),
  duration: z.number().int().min(0, VALIDATION_MESSAGES.min("Duration", 0)).nullable().optional(),
  metadata_: metadata(),
}).strict();

export const createCommunicationSchema = communicationBaseSchema.refine(
  (data) => {
    const parents = [data.customer_id, data.supplier_id, data.lead_id, data.opportunity_id];
    return parents.filter(Boolean).length === 1;
  },
  {
    message: "Exactly one of customer_id, supplier_id, lead_id, or opportunity_id must be provided",
    path: ["customer_id"],
  }
);

// ============================================================================
// Activity Schemas
// ============================================================================

export const activitySchema = baseEntitySchema.extend({
  customer_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  assigned_to: uuid().nullable().optional(),
  created_by: uuid().nullable().optional(),
  activity_type: ActivityTypeEnum,
  subject: z.string().min(1, VALIDATION_MESSAGES.required("Subject")),
  description: z.string().nullable().optional(),
  status: ActivityStatusEnum,
  priority: ActivityPriorityEnum,
  due_date: datetime(false),
  completed_at: datetime(false),
}).strict();

// Base activity object without refine
const activityBaseSchema = z.object({
  customer_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  assigned_to: uuid().nullable().optional(),
  activity_type: ActivityTypeEnum,
  subject: z.string().min(1, VALIDATION_MESSAGES.required("Subject")),
  description: z.string().nullable().optional(),
  status: ActivityStatusEnum.default("PENDING"),
  priority: ActivityPriorityEnum.default("medium"),
  due_date: datetime(false),
  metadata_: metadata(),
}).strict();

export const createActivitySchema = activityBaseSchema.refine(
  (data) => {
    const parents = [data.customer_id, data.lead_id, data.opportunity_id];
    return parents.filter(Boolean).length === 1;
  },
  {
    message: "Exactly one of customer_id, lead_id, or opportunity_id must be provided",
    path: ["customer_id"],
  }
);

export const updateActivitySchema = activityBaseSchema.partial();

export const completeActivitySchema = z.object({
  completed_at: datetime(false),
}).strict();

// ============================================================================
// Note Schemas
// ============================================================================

export const noteSchema = baseEntitySchema.extend({
  customer_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  contact_id: uuid().nullable().optional(),
  created_by: uuid().nullable().optional(),
  title: z.string().nullable().optional(),
  content: z.string().min(1, VALIDATION_MESSAGES.required("Content")),
  is_private: z.boolean().default(false),
  pinned: z.boolean().default(false),
}).strict();

// Base note object without refine
const noteBaseSchema = z.object({
  customer_id: uuid().nullable().optional(),
  lead_id: uuid().nullable().optional(),
  opportunity_id: uuid().nullable().optional(),
  contact_id: uuid().nullable().optional(),
  title: z.string().nullable().optional(),
  content: z.string().min(1, VALIDATION_MESSAGES.required("Content")),
  is_private: z.boolean().default(false),
  pinned: z.boolean().default(false),
  metadata_: metadata(),
}).strict();

export const createNoteSchema = noteBaseSchema.refine(
  (data) => {
    const parents = [data.customer_id, data.lead_id, data.opportunity_id, data.contact_id];
    return parents.filter(Boolean).length === 1;
  },
  {
    message: "Exactly one of customer_id, lead_id, opportunity_id, or contact_id must be provided",
    path: ["customer_id"],
  }
);

export const updateNoteSchema = noteBaseSchema.partial();

// ============================================================================
// Group Schemas
// ============================================================================

export const customerGroupSchema = baseEntitySchema.extend({
  name: z.string().min(1, VALIDATION_MESSAGES.required("Group name")),
  description: z.string().nullable().optional(),
  is_active: z.boolean().default(true),
  customer_count: z.number().int().min(0).optional(),
}).strict();

export const createGroupSchema = z.object({
  name: z.string().min(1, VALIDATION_MESSAGES.required("Group name")),
  description: z.string().nullable().optional(),
  is_active: z.boolean().default(true),
  metadata_: metadata(),
}).strict();

export const updateGroupSchema = createGroupSchema.partial().strict();

export const customerGroupAddSchema = z.object({
  customer_ids: z.array(uuid()).min(1, "At least one customer ID is required"),
}).strict();

// ============================================================================
// Segment Schemas
// ============================================================================

export const customerSegmentCriteriaSchema = z.object({
  status: CustomerStatusEnum.optional(),
  customer_type: CustomerTypeEnum.optional(),
  industry: z.string().optional(),
  country: z.string().optional(),
  annual_revenue: z.object({
    min: positiveNumber(false),
    max: positiveNumber(false),
  }).optional(),
  employee_count: z.object({
    min: z.number().int().min(0).optional(),
    max: z.number().int().min(0).optional(),
  }).optional(),
  credit_balance: z.object({
    min: z.number().optional(),
    max: z.number().optional(),
  }).optional(),
}).strict();

export const customerSegmentSchema = baseEntitySchema.extend({
  name: z.string().min(1, VALIDATION_MESSAGES.required("Segment name")),
  description: z.string().nullable().optional(),
  criteria: customerSegmentCriteriaSchema,
  is_active: z.boolean().default(true),
  customer_count: z.number().int().min(0).optional(),
}).strict();

export const createSegmentSchema = z.object({
  name: z.string().min(1, VALIDATION_MESSAGES.required("Segment name")),
  description: z.string().nullable().optional(),
  criteria: customerSegmentCriteriaSchema,
  is_active: z.boolean().default(true),
  metadata_: metadata(),
}).strict();

export const updateSegmentSchema = createSegmentSchema.partial().strict();

// ============================================================================
// Pipeline Summary Schema
// ============================================================================

export const pipelineStageSummarySchema = z.object({
  stage: OpportunityStageEnum,
  count: z.number().int().min(0),
  total_value: z.number().min(0),
  weighted_value: z.number().min(0),
});

export const pipelineSummarySchema = z.array(pipelineStageSummarySchema);

// ============================================================================
// Customer Detail Schema (with relations)
// ============================================================================

export const customerDetailSchema = customerSchema.extend({
  contacts: z.array(z.lazy(() => contactSchema)),
  communications: z.array(z.lazy(() => communicationSchema)),
  opportunities: z.array(z.lazy(() => opportunitySchema)),
  activities: z.array(z.lazy(() => activitySchema)),
  notes: z.array(z.lazy(() => noteSchema)),
  groups: z.array(z.lazy(() => customerGroupSchema)),
  primary_contact: z.lazy(() => contactSchema).nullable(),
});

// ============================================================================
// Pagination Schemas
// ============================================================================

export const paginationParamsSchema = z.object({
  limit: z.number().int().min(1).max(100).default(100).optional(),
  offset: z.number().int().min(0).default(0).optional(),
});

export const paginatedResponseSchema = <T extends z.ZodType>(itemSchema: T) =>
  z.object({
    items: z.array(itemSchema),
    total: z.number().int().min(0),
    page: z.number().int().min(1),
    page_size: z.number().int().min(1),
    pages: z.number().int().min(1),
  });

// ============================================================================
// API Response Schema
// ============================================================================

export const apiResponseSchema = <T extends z.ZodType>(dataSchema: T) =>
  z.object({
    data: dataSchema,
    message: z.string(),
  });

// ============================================================================
// TYPE EXPORTS (Derived from Zod)
// ============================================================================

// Core Types
export type Customer = z.infer<typeof customerSchema>;
export type CustomerDetail = z.infer<typeof customerDetailSchema>;
export type Supplier = z.infer<typeof supplierSchema>;
export type Contact = z.infer<typeof contactSchema>;
export type Lead = z.infer<typeof leadSchema>;
export type Opportunity = z.infer<typeof opportunitySchema>;
export type Communication = z.infer<typeof communicationSchema>;
export type Activity = z.infer<typeof activitySchema>;
export type Note = z.infer<typeof noteSchema>;
export type CustomerGroup = z.infer<typeof customerGroupSchema>;
export type CustomerSegment = z.infer<typeof customerSegmentSchema>;
export type PipelineStageSummary = z.infer<typeof pipelineStageSummarySchema>;

// Request Types
export type CreateCustomer = z.infer<typeof createCustomerSchema>;
export type UpdateCustomer = z.infer<typeof updateCustomerSchema>;
export type CreateSupplier = z.infer<typeof createSupplierSchema>;
export type UpdateSupplier = z.infer<typeof updateSupplierSchema>;
export type CreateSupplierFormValues = CreateSupplier;
export type UpdateSupplierFormValues = UpdateSupplier;
export type CreateContact = z.infer<typeof createContactSchema>;
export type UpdateContact = z.infer<typeof updateContactSchema>;
export type CreateContactFormValues = CreateContact;
export type CreateLead = z.infer<typeof createLeadSchema>;
export type UpdateLead = z.infer<typeof updateLeadSchema>;
export type CreateLeadFormValues = CreateLead;
export type UpdateLeadFormValues = UpdateLead;
export type LeadConvert = z.infer<typeof leadConvertSchema>;
export type CreateOpportunity = z.infer<typeof createOpportunitySchema>;
export type UpdateOpportunity = z.infer<typeof updateOpportunitySchema>;
export type CreateOpportunityFormValues = CreateOpportunity;
export type UpdateOpportunityFormValues = UpdateOpportunity;
export type WinOpportunity = z.infer<typeof winOpportunitySchema>;
export type LoseOpportunity = z.infer<typeof loseOpportunitySchema>;
export type CreateCommunication = z.infer<typeof createCommunicationSchema>;
export type CreateActivity = z.infer<typeof createActivitySchema>;
export type UpdateActivity = z.infer<typeof updateActivitySchema>;
export type CompleteActivity = z.infer<typeof completeActivitySchema>;
export type CreateNote = z.infer<typeof createNoteSchema>;
export type UpdateNote = z.infer<typeof updateNoteSchema>;
export type CreateGroup = z.infer<typeof createGroupSchema>;
export type UpdateGroup = z.infer<typeof updateGroupSchema>;
export type CustomerGroupAdd = z.infer<typeof customerGroupAddSchema>;
export type CreateSegment = z.infer<typeof createSegmentSchema>;
export type UpdateSegment = z.infer<typeof updateSegmentSchema>;
export type PaginationParams = z.infer<typeof paginationParamsSchema>;

// API Response Types
export type APIResponse<T> = z.infer<ReturnType<typeof apiResponseSchema<z.ZodType<T>>>>;

// Enum Types (for constants usage)
export type CustomerType = z.infer<typeof CustomerTypeEnum>;
export type CustomerStatus = z.infer<typeof CustomerStatusEnum>;
export type PaymentTerms = z.infer<typeof PaymentTermsEnum>;
export type LeadStatus = z.infer<typeof LeadStatusEnum>;
export type LeadSource = z.infer<typeof LeadSourceEnum>;
export type OpportunityStage = z.infer<typeof OpportunityStageEnum>;
export type CommunicationType = z.infer<typeof CommunicationTypeEnum>;
export type CommunicationDirection = z.infer<typeof CommunicationDirectionEnum>;
export type ActivityType = z.infer<typeof ActivityTypeEnum>;
export type ActivityStatus = z.infer<typeof ActivityStatusEnum>;
export type ActivityPriority = z.infer<typeof ActivityPriorityEnum>;