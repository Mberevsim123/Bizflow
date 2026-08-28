// schemas.ts
import { z } from "zod";

// ============================================================================
// Enums (Matching API exactly)
// ============================================================================

export const CustomerTypeEnum = z.enum(["business", "individual", "non_profit", "government"]);
export const CustomerStatusEnum = z.enum(["active", "inactive", "lead", "prospect", "churned"]);
export const PaymentTermsEnum = z.enum([
  "net_15", "net_30", "net_45", "net_60", 
  "due_on_receipt", "cod", "prepaid", "letter_of_credit"
]);
export const LeadStatusEnum = z.enum(["new", "contacted", "qualified", "unqualified", "converted", "lost"]);
export const LeadSourceEnum = z.enum([
  "website", "referral", "social_media", "email_campaign", 
  "event", "cold_call", "advertisement", "partner", "other"
]);
export const OpportunityStageEnum = z.enum([
  "prospecting", "qualification", "needs_analysis", "value_proposition",
  "decision_maker", "proposal", "negotiation", "closing", 
  "closed_won", "closed_lost"
]);
export const CommunicationTypeEnum = z.enum([
  "email", "phone_call", "meeting", "sms", "letter", "note", "task", "other"
]);
export const CommunicationDirectionEnum = z.enum(["inbound", "outbound"]);
export const ActivityTypeEnum = z.enum([
  "call", "email", "meeting", "task", "reminder", 
  "follow_up", "demo", "presentation", "review", "other"
]);
export const ActivityStatusEnum = z.enum(["pending", "in_progress", "completed", "cancelled", "deferred"]);
export const ActivityPriorityEnum = z.enum(["low", "medium", "high", "urgent"]);

// ============================================================================
// Helper
// ============================================================================

const metadata = () => z.record(z.unknown()).nullable().optional();

// ============================================================================
// Base Entity Schema
// ============================================================================

export const baseEntitySchema = z.object({
  id: z.string().uuid(),
  organization_id: z.string().uuid(),
  metadata_: metadata(),
  created_at: z.string().datetime(),
  updated_at: z.string().datetime(),
});

// ============================================================================
// Customer Schemas
// ============================================================================

export const customerSchema = baseEntitySchema.extend({
  customer_type: CustomerTypeEnum,
  company_name: z.string().nullable(),
  display_name: z.string(),
  email: z.string().email().nullable(),
  phone: z.string().nullable(),
  tax_id: z.string().nullable(),
  website: z.string().url().nullable(),
  industry: z.string().nullable(),
  employee_count: z.number().int().positive().nullable(),
  annual_revenue: z.number().positive().nullable(),
  status: CustomerStatusEnum,
  payment_terms: PaymentTermsEnum.nullable(),
  credit_limit: z.number().positive().nullable(),
  credit_balance: z.number(),
  address_line1: z.string().nullable(),
  address_line2: z.string().nullable(),
  city: z.string().nullable(),
  state: z.string().nullable(),
  country: z.string().nullable(),
  postal_code: z.string().nullable(),
  billing_address: z.record(z.unknown()).nullable(),
  shipping_address: z.record(z.unknown()).nullable(),
  deleted_at: z.string().datetime().nullable(),
});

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
// Supplier Schemas
// ============================================================================

export const supplierSchema = baseEntitySchema.extend({
  company_name: z.string(),
  display_name: z.string(),
  email: z.string().email().nullable(),
  phone: z.string().nullable(),
  tax_id: z.string().nullable(),
  website: z.string().url().nullable(),
  industry: z.string().nullable(),
  status: CustomerStatusEnum,
  payment_terms: PaymentTermsEnum.nullable(),
  lead_time_days: z.number().int().positive().nullable(),
  address_line1: z.string().nullable(),
  address_line2: z.string().nullable(),
  city: z.string().nullable(),
  state: z.string().nullable(),
  country: z.string().nullable(),
  postal_code: z.string().nullable(),
  deleted_at: z.string().datetime().nullable(),
});

// ============================================================================
// Contact Schemas
// ============================================================================

export const contactSchema = baseEntitySchema.extend({
  customer_id: z.string().uuid().nullable(),
  supplier_id: z.string().uuid().nullable(),
  first_name: z.string(),
  last_name: z.string(),
  email: z.string().email().nullable(),
  phone: z.string().nullable(),
  mobile: z.string().nullable(),
  job_title: z.string().nullable(),
  department: z.string().nullable(),
  is_primary: z.boolean(),
  is_active: z.boolean(),
  preferred_contact_method: z.string().nullable(),
  notes: z.string().nullable(),
});

// ============================================================================
// Lead Schemas
// ============================================================================

export const leadSchema = baseEntitySchema.extend({
  assigned_to: z.string().uuid().nullable(),
  company_name: z.string(),
  contact_name: z.string(),
  email: z.string().email().nullable(),
  phone: z.string().nullable(),
  source: LeadSourceEnum,
  status: LeadStatusEnum,
  score: z.number().int(),
  industry: z.string().nullable(),
  company_size: z.string().nullable(),
  notes: z.string().nullable(),
  converted_at: z.string().datetime().nullable(),
  converted_customer_id: z.string().uuid().nullable(),
});

// ============================================================================
// Opportunity Schemas
// ============================================================================

export const opportunitySchema = baseEntitySchema.extend({
  customer_id: z.string().uuid().nullable(),
  assigned_to: z.string().uuid().nullable(),
  name: z.string(),
  description: z.string().nullable(),
  stage: OpportunityStageEnum,
  value: z.number().positive().nullable(),
  probability: z.number().min(0).max(100),
  expected_close_date: z.string().datetime().nullable(),
  actual_close_date: z.string().datetime().nullable(),
  won_at: z.string().datetime().nullable(),
  lost_at: z.string().datetime().nullable(),
  loss_reason: z.string().nullable(),
});

// ============================================================================
// Communication Schemas
// ============================================================================

export const communicationSchema = baseEntitySchema.extend({
  customer_id: z.string().uuid().nullable(),
  supplier_id: z.string().uuid().nullable(),
  lead_id: z.string().uuid().nullable(),
  opportunity_id: z.string().uuid().nullable(),
  contact_id: z.string().uuid().nullable(),
  created_by: z.string().uuid().nullable(),
  communication_type: CommunicationTypeEnum,
  direction: CommunicationDirectionEnum,
  subject: z.string().nullable(),
  content: z.string().nullable(),
  scheduled_at: z.string().datetime().nullable(),
  occurred_at: z.string().datetime().nullable(),
  duration: z.number().int().positive().nullable(),
});

// ============================================================================
// Activity Schemas
// ============================================================================

export const activitySchema = baseEntitySchema.extend({
  customer_id: z.string().uuid().nullable(),
  lead_id: z.string().uuid().nullable(),
  opportunity_id: z.string().uuid().nullable(),
  assigned_to: z.string().uuid().nullable(),
  created_by: z.string().uuid().nullable(),
  activity_type: ActivityTypeEnum,
  subject: z.string(),
  description: z.string().nullable(),
  status: ActivityStatusEnum,
  priority: ActivityPriorityEnum,
  due_date: z.string().datetime().nullable(),
  completed_at: z.string().datetime().nullable(),
});

// ============================================================================
// Note Schemas
// ============================================================================

export const noteSchema = baseEntitySchema.extend({
  customer_id: z.string().uuid().nullable(),
  lead_id: z.string().uuid().nullable(),
  opportunity_id: z.string().uuid().nullable(),
  contact_id: z.string().uuid().nullable(),
  created_by: z.string().uuid().nullable(),
  title: z.string().nullable(),
  content: z.string(),
  is_private: z.boolean(),
  pinned: z.boolean(),
});

// ============================================================================
// Group Schemas
// ============================================================================

export const customerGroupSchema = baseEntitySchema.extend({
  name: z.string(),
  description: z.string().nullable(),
  is_active: z.boolean(),
  customer_count: z.number().int().optional(),
});

// ============================================================================
// Segment Schemas
// ============================================================================

export const customerSegmentCriteriaSchema = z.object({
  status: CustomerStatusEnum.optional(),
  customer_type: CustomerTypeEnum.optional(),
  industry: z.string().optional(),
  country: z.string().optional(),
  annual_revenue: z.object({
    min: z.number().positive().optional(),
    max: z.number().positive().optional(),
  }).optional(),
  employee_count: z.object({
    min: z.number().int().positive().optional(),
    max: z.number().int().positive().optional(),
  }).optional(),
  credit_balance: z.object({
    min: z.number().optional(),
    max: z.number().optional(),
  }).optional(),
});

export const customerSegmentSchema = baseEntitySchema.extend({
  name: z.string(),
  description: z.string().nullable(),
  criteria: customerSegmentCriteriaSchema,
  is_active: z.boolean(),
  customer_count: z.number().int().optional(),
});

// ============================================================================
// Pipeline Summary Schema
// ============================================================================

export const pipelineStageSummarySchema = z.object({
  stage: OpportunityStageEnum,
  count: z.number().int(),
  total_value: z.number(),
  avg_probability: z.number(),
});

export const pipelineSummarySchema = z.array(pipelineStageSummarySchema);

// ============================================================================
// Request Schemas (for creating/updating)
// ============================================================================

export const createCustomerSchema = z.object({
  customer_type: CustomerTypeEnum.default("business"),
  company_name: z.string().optional(),
  display_name: z.string().min(1, "Display name is required"),
  email: z.string().email("Invalid email").optional().nullable(),
  phone: z.string().optional().nullable(),
  tax_id: z.string().optional().nullable(),
  website: z.string().url("Invalid URL").optional().nullable(),
  industry: z.string().optional().nullable(),
  employee_count: z.number().int().min(0).optional().nullable(),
  annual_revenue: z.number().min(0).optional().nullable(),
  status: CustomerStatusEnum.default("active"),
  payment_terms: PaymentTermsEnum.optional().nullable(),
  credit_limit: z.number().min(0).optional().nullable(),
  address_line1: z.string().optional().nullable(),
  address_line2: z.string().optional().nullable(),
  city: z.string().optional().nullable(),
  state: z.string().optional().nullable(),
  country: z.string().optional().nullable(),
  postal_code: z.string().optional().nullable(),
  billing_address: z.record(z.unknown()).optional().nullable(),
  shipping_address: z.record(z.unknown()).optional().nullable(),
  metadata_: metadata(),
});

export const updateCustomerSchema = createCustomerSchema.partial();

export const createSupplierSchema = z.object({
  company_name: z.string().min(1, "Company name is required"),
  display_name: z.string().optional(),
  email: z.string().email("Invalid email").optional().nullable(),
  phone: z.string().optional().nullable(),
  tax_id: z.string().optional().nullable(),
  website: z.string().url("Invalid URL").optional().nullable(),
  industry: z.string().optional().nullable(),
  status: CustomerStatusEnum.default("active"),
  payment_terms: PaymentTermsEnum.optional().nullable(),
  lead_time_days: z.number().int().min(0).optional().nullable(),
  address_line1: z.string().optional().nullable(),
  address_line2: z.string().optional().nullable(),
  city: z.string().optional().nullable(),
  state: z.string().optional().nullable(),
  country: z.string().optional().nullable(),
  postal_code: z.string().optional().nullable(),
  metadata_: metadata(),
});

export const updateSupplierSchema = createSupplierSchema.partial();

export const createContactSchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID").optional().nullable(),
  supplier_id: z.string().uuid("Invalid supplier ID").optional().nullable(),
  first_name: z.string().min(1, "First name is required"),
  last_name: z.string().min(1, "Last name is required"),
  email: z.string().email("Invalid email").optional().nullable(),
  phone: z.string().optional().nullable(),
  mobile: z.string().optional().nullable(),
  job_title: z.string().optional().nullable(),
  department: z.string().optional().nullable(),
  is_primary: z.boolean().default(false),
  is_active: z.boolean().default(true),
  preferred_contact_method: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  metadata_: metadata(),
}).refine((data) => data.customer_id || data.supplier_id, {
  message: "Either customer_id or supplier_id is required",
  path: ["customer_id"],
});

export const updateContactSchema = createContactSchema.partial();

export const createLeadSchema = z.object({
  assigned_to: z.string().uuid("Invalid user ID").optional().nullable(),
  company_name: z.string().min(1, "Company name is required"),
  contact_name: z.string().min(1, "Contact name is required"),
  email: z.string().email("Invalid email").optional().nullable(),
  phone: z.string().optional().nullable(),
  source: LeadSourceEnum.default("other"),
  status: LeadStatusEnum.default("new"),
  score: z.number().int().min(0).max(100).default(0),
  industry: z.string().optional().nullable(),
  company_size: z.string().optional().nullable(),
  notes: z.string().optional().nullable(),
  metadata_: metadata(),
});

export const updateLeadSchema = createLeadSchema.partial();

export const createOpportunitySchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID").optional().nullable(),
  assigned_to: z.string().uuid("Invalid user ID").optional().nullable(),
  name: z.string().min(1, "Opportunity name is required"),
  description: z.string().optional().nullable(),
  stage: OpportunityStageEnum.default("prospecting"),
  value: z.number().min(0).optional().nullable(),
  probability: z.number().int().min(0).max(100).default(0),
  expected_close_date: z.string().optional().nullable(),
  metadata_: metadata(),
});

export const updateOpportunitySchema = createOpportunitySchema.partial().extend({
  loss_reason: z.string().optional().nullable(),
});

export const winOpportunitySchema = z.object({
  actual_close_date: z.string().datetime().optional(),
});

export const loseOpportunitySchema = z.object({
  loss_reason: z.string().min(1, "Loss reason is required"),
  actual_close_date: z.string().datetime().optional(),
});

export const createCommunicationSchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID").optional().nullable(),
  supplier_id: z.string().uuid("Invalid supplier ID").optional().nullable(),
  lead_id: z.string().uuid("Invalid lead ID").optional().nullable(),
  opportunity_id: z.string().uuid("Invalid opportunity ID").optional().nullable(),
  contact_id: z.string().uuid("Invalid contact ID").optional().nullable(),
  communication_type: CommunicationTypeEnum,
  direction: CommunicationDirectionEnum.default("outbound"),
  subject: z.string().optional().nullable(),
  content: z.string().optional().nullable(),
  scheduled_at: z.string().optional().nullable(),
  occurred_at: z.string().optional().nullable(),
  duration: z.number().int().min(0).optional().nullable(),
  metadata_: metadata(),
});

export const createActivitySchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID").optional().nullable(),
  lead_id: z.string().uuid("Invalid lead ID").optional().nullable(),
  opportunity_id: z.string().uuid("Invalid opportunity ID").optional().nullable(),
  assigned_to: z.string().uuid("Invalid user ID").optional().nullable(),
  activity_type: ActivityTypeEnum,
  subject: z.string().min(1, "Subject is required"),
  description: z.string().optional().nullable(),
  status: ActivityStatusEnum.default("pending"),
  priority: ActivityPriorityEnum.default("medium"),
  due_date: z.string().optional().nullable(),
  metadata_: metadata(),
});

export const updateActivitySchema = createActivitySchema.partial();

export const completeActivitySchema = z.object({
  completed_at: z.string().datetime().optional(),
});

export const createNoteSchema = z.object({
  customer_id: z.string().uuid("Invalid customer ID").optional().nullable(),
  lead_id: z.string().uuid("Invalid lead ID").optional().nullable(),
  opportunity_id: z.string().uuid("Invalid opportunity ID").optional().nullable(),
  contact_id: z.string().uuid("Invalid contact ID").optional().nullable(),
  title: z.string().optional().nullable(),
  content: z.string().min(1, "Content is required"),
  is_private: z.boolean().default(false),
  pinned: z.boolean().default(false),
  metadata_: metadata(),
});

export const updateNoteSchema = createNoteSchema.partial();

export const createGroupSchema = z.object({
  name: z.string().min(1, "Group name is required"),
  description: z.string().optional().nullable(),
  is_active: z.boolean().default(true),
  metadata_: metadata(),
});

export const updateGroupSchema = createGroupSchema.partial();

export const createSegmentSchema = z.object({
  name: z.string().min(1, "Segment name is required"),
  description: z.string().optional().nullable(),
  criteria: customerSegmentCriteriaSchema,
  is_active: z.boolean().default(true),
  metadata_: metadata(),
});

export const updateSegmentSchema = createSegmentSchema.partial();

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
export type CreateContact = z.infer<typeof createContactSchema>;
export type UpdateContact = z.infer<typeof updateContactSchema>;
export type CreateLead = z.infer<typeof createLeadSchema>;
export type UpdateLead = z.infer<typeof updateLeadSchema>;
export type CreateOpportunity = z.infer<typeof createOpportunitySchema>;
export type UpdateOpportunity = z.infer<typeof updateOpportunitySchema>;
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
export type CreateSegment = z.infer<typeof createSegmentSchema>;
export type UpdateSegment = z.infer<typeof updateSegmentSchema>;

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