// ============================================================
// FILE: features/crm/types.ts
// ============================================================

/**
 * CRM Module Types
 * 
 * These types are aligned with the backend Pydantic schemas and SQLAlchemy models.
 * Only fields that are relevant for UI display and form input are included.
 * 
 * Key alignment points:
 * - metadata_ field (with underscore) matches backend's metadata_ column
 * - Enums use UPPERCASE values matching backend enum definitions
 * - Parent entity constraints are documented where applicable
 * - All timestamps are ISO-8601 strings
 */

// ===== Enums =====

export type CustomerType = 'BUSINESS' | 'INDIVIDUAL';

export type CustomerStatus = 'ACTIVE' | 'INACTIVE' | 'SUSPENDED';

export type LeadStatus = 'NEW' | 'CONTACTED' | 'QUALIFIED' | 'UNQUALIFIED' | 'NEGOTIATING' | 'CONVERTED';

export type LeadSource = 'WEBSITE' | 'REFERRAL' | 'SOCIAL_MEDIA' | 'EVENT' | 'EMAIL' | 'COLD_CALL' | 'PARTNER' | 'OTHER';

export type OpportunityStage = 
  | 'PROSPECTING' 
  | 'QUALIFICATION' 
  | 'NEEDS_ANALYSIS' 
  | 'VALUE_PROPOSITION' 
  | 'DECISION_MAKERS' 
  | 'PROPOSAL' 
  | 'NEGOTIATION' 
  | 'CLOSED_WON' 
  | 'CLOSED_LOST';

export type CommunicationType = 'EMAIL' | 'PHONE' | 'MEETING' | 'CHAT' | 'NOTE' | 'LETTER' | 'SMS';

export type CommunicationDirection = 'INBOUND' | 'OUTBOUND';

export type ActivityType = 'CALL' | 'MEETING' | 'TASK' | 'EMAIL' | 'DEMO' | 'FOLLOWUP' | 'OTHER';

export type ActivityStatus = 'PENDING' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED' | 'DEFERRED';

export type PaymentTerms = 'NET_15' | 'NET_30' | 'NET_45' | 'NET_60' | 'NET_90' | 'COD' | 'PREPAID';

export type ActivityPriority = 'low' | 'medium' | 'high' | 'urgent';

// ===== Address =====

export interface Address {
  address_line1: string | null;
  address_line2: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
  postal_code: string | null;
}

// ===== Customer =====

/**
 * NOTE ON `metadata_`: Uses underscore to match backend's SQLAlchemy column.
 * Sending `metadata` instead of `metadata_` means the value never reaches the database.
 */
export interface Customer {
  id: string;
  organization_id: string;
  customer_type: CustomerType;
  display_name: string;
  company_name: string | null;
  email: string | null;
  phone: string | null;
  website: string | null;
  industry: string | null;
  employee_count: number | null;
  annual_revenue: number | null;
  status: CustomerStatus;
  payment_terms: PaymentTerms | null;
  credit_limit: number | null;
  credit_balance: number;
  address_line1: string | null;
  address_line2: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
  postal_code: string | null;
  billing_address: Record<string, unknown> | null;
  shipping_address: Record<string, unknown> | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
}

/**
 * Extended customer view with related data for detail page.
 */
export interface CustomerDetail extends Customer {
  contacts: Contact[];
  communications: Communication[];
  opportunities: Opportunity[];
  activities: Activity[];
  notes: Note[];
  groups: CustomerGroup[];
  primary_contact: Contact | null;
}

// ===== Supplier =====

export interface Supplier {
  id: string;
  organization_id: string;
  company_name: string;
  display_name: string;
  email: string | null;
  phone: string | null;
  website: string | null;
  industry: string | null;
  status: CustomerStatus;
  payment_terms: PaymentTerms | null;
  lead_time_days: number | null;
  address_line1: string | null;
  address_line2: string | null;
  city: string | null;
  state: string | null;
  country: string | null;
  postal_code: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
}

// ===== Contact =====

/**
 * Parent constraint: Exactly one of customer_id or supplier_id must be set.
 * Mirrors backend's ck_contacts_exactly_one_parent constraint.
 */
export interface Contact {
  id: string;
  organization_id: string;
  customer_id: string | null;
  supplier_id: string | null;
  first_name: string;
  last_name: string;
  full_name: string; // Computed from first_name + last_name
  email: string | null;
  phone: string | null;
  mobile: string | null;
  job_title: string | null;
  department: string | null;
  is_primary: boolean;
  is_active: boolean;
  preferred_contact_method: string | null;
  notes: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Lead =====

export interface Lead {
  id: string;
  organization_id: string;
  assigned_to: string | null;
  company_name: string;
  contact_name: string;
  email: string | null;
  phone: string | null;
  source: LeadSource;
  status: LeadStatus;
  score: number;
  industry: string | null;
  company_size: string | null;
  notes: string | null;
  converted_at: string | null;
  converted_customer_id: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Opportunity =====

export interface Opportunity {
  id: string;
  organization_id: string;
  customer_id: string | null;
  assigned_to: string | null;
  name: string;
  description: string | null;
  stage: OpportunityStage;
  value: number | null;
  probability: number;
  expected_close_date: string | null;
  actual_close_date: string | null;
  won_at: string | null;
  lost_at: string | null;
  loss_reason: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Communication =====

/**
 * Parent constraint: Exactly one of customer_id, supplier_id, lead_id, or
 * opportunity_id must be set. Mirrors backend's
 * ck_communications_exactly_one_parent constraint.
 * contact_id is optional — points to who was spoken to.
 */
export interface Communication {
  id: string;
  organization_id: string;
  customer_id: string | null;
  supplier_id: string | null;
  lead_id: string | null;
  opportunity_id: string | null;
  contact_id: string | null;
  created_by: string | null;
  communication_type: CommunicationType;
  direction: CommunicationDirection;
  subject: string | null;
  content: string | null;
  scheduled_at: string | null;
  occurred_at: string | null;
  duration: number | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Activity =====

/**
 * Parent constraint: Exactly one of customer_id, lead_id, or opportunity_id
 * must be set. Mirrors backend's ck_activities_exactly_one_parent constraint.
 */
export interface Activity {
  id: string;
  organization_id: string;
  customer_id: string | null;
  lead_id: string | null;
  opportunity_id: string | null;
  assigned_to: string | null;
  created_by: string | null;
  activity_type: ActivityType;
  subject: string;
  description: string | null;
  status: ActivityStatus;
  priority: ActivityPriority;
  due_date: string | null;
  completed_at: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Note =====

/**
 * Parent constraint: Exactly one of customer_id, lead_id, opportunity_id,
 * or contact_id must be set. Mirrors backend's ck_notes_exactly_one_parent.
 * 
 * Private notes: Only creator can view/update. Enforced at backend service layer.
 */
export interface Note {
  id: string;
  organization_id: string;
  customer_id: string | null;
  lead_id: string | null;
  opportunity_id: string | null;
  contact_id: string | null;
  created_by: string | null;
  title: string | null;
  content: string;
  is_private: boolean;
  pinned: boolean;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

// ===== Customer Group =====

export interface CustomerGroup {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  customer_count?: number; // Transient, populated by backend on read
}

// ===== Customer Segment =====

export interface CustomerSegmentCriteria {
  status?: CustomerStatus;
  customer_type?: CustomerType;
  industry?: string;
  country?: string;
  annual_revenue?: { min?: number; max?: number };
  employee_count?: { min?: number; max?: number };
  credit_balance?: { min?: number; max?: number };
}

export interface CustomerSegment {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  criteria: CustomerSegmentCriteria;
  is_active: boolean;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  customer_count?: number; // Transient, recomputed on every read
}

// ===== Pipeline =====

export interface PipelineSummary {
  stage: OpportunityStage;
  count: number;
  total_value: number;
  weighted_value: number;
}

// ===== Request Types =====

export interface CreateCustomerRequest {
  customer_type?: CustomerType;
  display_name: string;
  company_name?: string | null;
  email?: string | null;
  phone?: string | null;
  website?: string | null;
  industry?: string | null;
  employee_count?: number | null;
  annual_revenue?: number | null;
  status?: CustomerStatus;
  payment_terms?: PaymentTerms | null;
  credit_limit?: number | null;
  address_line1?: string | null;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  country?: string | null;
  postal_code?: string | null;
  billing_address?: Record<string, unknown> | null;
  shipping_address?: Record<string, unknown> | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateCustomerRequest = Partial<Omit<CreateCustomerRequest, 'display_name'>> & {
  display_name?: string | null;
};

export interface CreateSupplierRequest {
  company_name: string;
  display_name?: string | null;
  email?: string | null;
  phone?: string | null;
  website?: string | null;
  industry?: string | null;
  status?: CustomerStatus;
  payment_terms?: PaymentTerms | null;
  lead_time_days?: number | null;
  address_line1?: string | null;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  country?: string | null;
  postal_code?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateSupplierRequest = Partial<Omit<CreateSupplierRequest, 'company_name'>> & {
  company_name?: string | null;
};

export interface CreateContactRequest {
  customer_id?: string | null;
  supplier_id?: string | null;
  first_name: string;
  last_name: string;
  email?: string | null;
  phone?: string | null;
  mobile?: string | null;
  job_title?: string | null;
  department?: string | null;
  is_primary?: boolean;
  is_active?: boolean;
  preferred_contact_method?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateContactRequest = Partial<Omit<CreateContactRequest, 'first_name' | 'last_name'>> & {
  first_name?: string | null;
  last_name?: string | null;
};

export interface CreateLeadRequest {
  assigned_to?: string | null;
  company_name: string;
  contact_name: string;
  email?: string | null;
  phone?: string | null;
  source?: LeadSource;
  status?: Exclude<LeadStatus, 'CONVERTED'>;
  score?: number;
  industry?: string | null;
  company_size?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateLeadRequest = Partial<Omit<CreateLeadRequest, 'company_name' | 'contact_name'>> & {
  company_name?: string | null;
  contact_name?: string | null;
  status?: Exclude<LeadStatus, 'CONVERTED'>;
};

export interface LeadConvertRequest {
  customer_data: CreateCustomerRequest;
}

export interface CreateOpportunityRequest {
  customer_id?: string | null;
  assigned_to?: string | null;
  name: string;
  description?: string | null;
  stage?: OpportunityStage;
  value?: number | null;
  probability?: number;
  expected_close_date?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateOpportunityRequest = Partial<Omit<CreateOpportunityRequest, 'name'>> & {
  name?: string | null;
  loss_reason?: string | null;
};

export interface OpportunityWinRequest {
  actual_close_date?: string | null;
}

export interface OpportunityLoseRequest {
  loss_reason: string;
  actual_close_date?: string | null;
}

export interface CreateCommunicationRequest {
  customer_id?: string | null;
  supplier_id?: string | null;
  lead_id?: string | null;
  opportunity_id?: string | null;
  contact_id?: string | null;
  communication_type: CommunicationType;
  direction?: CommunicationDirection;
  subject?: string | null;
  content?: string | null;
  scheduled_at?: string | null;
  occurred_at?: string | null;
  duration?: number | null;
  metadata_?: Record<string, unknown> | null;
}

export interface CreateActivityRequest {
  customer_id?: string | null;
  lead_id?: string | null;
  opportunity_id?: string | null;
  assigned_to?: string | null;
  activity_type: ActivityType;
  subject: string;
  description?: string | null;
  status?: ActivityStatus;
  priority?: ActivityPriority;
  due_date?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateActivityRequest = Partial<Omit<CreateActivityRequest, 'activity_type' | 'subject'>> & {
  activity_type?: ActivityType | null;
  subject?: string | null;
};

export interface ActivityCompleteRequest {
  completed_at?: string | null;
}

export interface CreateNoteRequest {
  customer_id?: string | null;
  lead_id?: string | null;
  opportunity_id?: string | null;
  contact_id?: string | null;
  title?: string | null;
  content: string;
  is_private?: boolean;
  pinned?: boolean;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateNoteRequest = Partial<Omit<CreateNoteRequest, 'content'>> & {
  content?: string | null;
};

export interface CreateGroupRequest {
  name: string;
  description?: string | null;
  is_active?: boolean;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateGroupRequest = Partial<Omit<CreateGroupRequest, 'name'>> & {
  name?: string | null;
};

export interface CustomerGroupAddRequest {
  customer_ids: string[];
}

export interface CreateCustomerSegmentRequest {
  name: string;
  description?: string | null;
  criteria: CustomerSegmentCriteria;
  is_active?: boolean;
  metadata_?: Record<string, unknown> | null;
}

export type UpdateCustomerSegmentRequest = Partial<Omit<CreateCustomerSegmentRequest, 'name'>> & {
  name?: string | null;
};

// ===== Pagination =====

export interface PaginationParams {
  limit?: number;
  offset?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ===== API Response =====

export interface APIResponse<T> {
  data: T;
  message: string;
}