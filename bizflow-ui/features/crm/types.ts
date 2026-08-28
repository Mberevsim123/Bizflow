// ===== Customer Types =====
export type CustomerType = "business" | "individual" | "non_profit" | "government"
export type CustomerStatus = "active" | "inactive" | "lead" | "prospect" | "churned"
export type PaymentTerms = "net_15" | "net_30" | "net_45" | "net_60" | "due_on_receipt" | "cod" | "prepaid" | "letter_of_credit"

// NOTE ON `metadata_`: every entity below carries its JSON metadata field
// as `metadata_`, not `metadata`. This matches the backend's Pydantic
// field name exactly (see CustomerResponse etc.) -- the ORM attribute is
// `metadata_` because SQLAlchemy's declarative Base already reserves
// `metadata` for its own registry, and the API schemas were kept
// consistent with that rather than aliased. Sending `metadata` instead
// of `metadata_` in a request body is silently dropped by Pydantic
// (unknown fields are ignored by default), so this isn't cosmetic --
// using the wrong key here means the value never reaches the database.

export interface Customer {
  id: string
  organization_id: string
  customer_type: CustomerType
  company_name: string | null
  display_name: string
  email: string | null
  phone: string | null
  tax_id: string | null
  website: string | null
  industry: string | null
  employee_count: number | null
  annual_revenue: number | null
  status: CustomerStatus
  payment_terms: PaymentTerms | null
  credit_limit: number | null
  credit_balance: number
  address_line1: string | null
  address_line2: string | null
  city: string | null
  state: string | null
  country: string | null
  postal_code: string | null
  billing_address: Record<string, unknown> | null
  shipping_address: Record<string, unknown> | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
  deleted_at: string | null
}

export interface CustomerDetail extends Customer {
  contacts: Contact[]
  communications: Communication[]
  opportunities: Opportunity[]
  activities: Activity[]
  notes: Note[]
  groups: CustomerGroup[]
  primary_contact: Contact | null
}

// ===== Supplier Types =====
export interface Supplier {
  id: string
  organization_id: string
  company_name: string
  display_name: string
  email: string | null
  phone: string | null
  tax_id: string | null
  website: string | null
  industry: string | null
  status: CustomerStatus
  payment_terms: PaymentTerms | null
  lead_time_days: number | null
  address_line1: string | null
  address_line2: string | null
  city: string | null
  state: string | null
  country: string | null
  postal_code: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
  deleted_at: string | null
}

// ===== Contact Types =====
export interface Contact {
  id: string
  organization_id: string
  customer_id: string | null
  supplier_id: string | null
  first_name: string
  last_name: string
  email: string | null
  phone: string | null
  mobile: string | null
  job_title: string | null
  department: string | null
  is_primary: boolean
  is_active: boolean
  preferred_contact_method: string | null
  notes: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Lead Types =====
export type LeadStatus = "new" | "contacted" | "qualified" | "unqualified" | "converted" | "lost"
export type LeadSource = "website" | "referral" | "social_media" | "email_campaign" | "event" | "cold_call" | "advertisement" | "partner" | "other"

export interface Lead {
  id: string
  organization_id: string
  assigned_to: string | null
  company_name: string
  contact_name: string
  email: string | null
  phone: string | null
  source: LeadSource
  status: LeadStatus
  score: number
  industry: string | null
  company_size: string | null
  notes: string | null
  converted_at: string | null
  converted_customer_id: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Opportunity Types =====
export type OpportunityStage = "prospecting" | "qualification" | "needs_analysis" | "value_proposition" | "decision_maker" | "proposal" | "negotiation" | "closing" | "closed_won" | "closed_lost"

export interface Opportunity {
  id: string
  organization_id: string
  customer_id: string | null
  assigned_to: string | null
  name: string
  description: string | null
  stage: OpportunityStage
  value: number | null
  probability: number
  expected_close_date: string | null
  actual_close_date: string | null
  won_at: string | null
  lost_at: string | null
  loss_reason: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Communication Types =====
export type CommunicationType = "email" | "phone_call" | "meeting" | "sms" | "letter" | "note" | "task" | "other"
export type CommunicationDirection = "inbound" | "outbound"

export interface Communication {
  id: string
  organization_id: string
  customer_id: string | null
  supplier_id: string | null
  lead_id: string | null
  opportunity_id: string | null
  contact_id: string | null
  created_by: string | null
  communication_type: CommunicationType
  direction: CommunicationDirection
  subject: string | null
  content: string | null
  scheduled_at: string | null
  occurred_at: string | null
  duration: number | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Activity Types =====
export type ActivityType = "call" | "email" | "meeting" | "task" | "reminder" | "follow_up" | "demo" | "presentation" | "review" | "other"
export type ActivityStatus = "pending" | "in_progress" | "completed" | "cancelled" | "deferred"
// Matches the backend's ck_activities_priority_valid check constraint /
// the ActivityPriority Literal in the Pydantic schemas -- any other
// string is rejected by the API, so it's rejected here too.
export type ActivityPriority = "low" | "medium" | "high" | "urgent"

export interface Activity {
  id: string
  organization_id: string
  customer_id: string | null
  lead_id: string | null
  opportunity_id: string | null
  assigned_to: string | null
  created_by: string | null
  activity_type: ActivityType
  subject: string
  description: string | null
  status: ActivityStatus
  priority: ActivityPriority
  due_date: string | null
  completed_at: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Note Types =====
export interface Note {
  id: string
  organization_id: string
  customer_id: string | null
  lead_id: string | null
  opportunity_id: string | null
  contact_id: string | null
  created_by: string | null
  title: string | null
  content: string
  is_private: boolean
  pinned: boolean
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Customer Group Types =====
export interface CustomerGroup {
  id: string
  organization_id: string
  name: string
  description: string | null
  is_active: boolean
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Populated by the backend (CRMService.get_group / get_groups) as a
  // transient, non-persisted count -- not present on every response,
  // hence optional here too.
  customer_count?: number
}

// ===== Customer Segment Types =====
// Mirrors CustomerSegmentResponse. `criteria` is intentionally loose --
// it's evaluated server-side against a whitelisted set of Customer
// columns (status, customer_type, industry, country, plus min/max range
// filters on annual_revenue / employee_count / credit_balance). See
// CustomerRepository.count_matching's docstring for the exact shape.
export interface CustomerSegmentCriteria {
  status?: CustomerStatus
  customer_type?: CustomerType
  industry?: string
  country?: string
  annual_revenue?: { min?: number; max?: number }
  employee_count?: { min?: number; max?: number }
  credit_balance?: { min?: number; max?: number }
}

export interface CustomerSegment {
  id: string
  organization_id: string
  name: string
  description: string | null
  criteria: CustomerSegmentCriteria
  is_active: boolean
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
  // Populated by the backend as a transient count of currently-matching
  // customers -- recomputed on every read, never stored.
  customer_count?: number
}

// ===== Request Types =====
export interface CreateCustomerRequest {
  customer_type?: CustomerType
  company_name?: string
  display_name: string
  email?: string
  phone?: string
  tax_id?: string
  website?: string
  industry?: string
  employee_count?: number
  annual_revenue?: number
  status?: CustomerStatus
  payment_terms?: PaymentTerms
  credit_limit?: number
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  billing_address?: Record<string, unknown>
  shipping_address?: Record<string, unknown>
  metadata_?: Record<string, unknown>
}

export interface UpdateCustomerRequest {
  customer_type?: CustomerType
  company_name?: string
  display_name?: string
  email?: string
  phone?: string
  tax_id?: string
  website?: string
  industry?: string
  employee_count?: number
  annual_revenue?: number
  status?: CustomerStatus
  payment_terms?: PaymentTerms
  credit_limit?: number
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  billing_address?: Record<string, unknown>
  shipping_address?: Record<string, unknown>
  metadata_?: Record<string, unknown>
}

export interface CreateSupplierRequest {
  company_name: string
  display_name?: string
  email?: string
  phone?: string
  tax_id?: string
  website?: string
  industry?: string
  status?: CustomerStatus
  payment_terms?: PaymentTerms
  lead_time_days?: number
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  metadata_?: Record<string, unknown>
}

export interface UpdateSupplierRequest {
  company_name?: string
  display_name?: string
  email?: string
  phone?: string
  tax_id?: string
  website?: string
  industry?: string
  status?: CustomerStatus
  payment_terms?: PaymentTerms
  lead_time_days?: number
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  metadata_?: Record<string, unknown>
}

// `customer_id`/`supplier_id`: exactly one must be set (enforced by the
// backend's ck_contacts_exactly_one_parent constraint and mirrored in
// ContactCreateRequest's validator) -- not expressible as a plain
// interface without a discriminated union, so it's enforced at the API
// boundary rather than the type boundary here.
export interface CreateContactRequest {
  customer_id?: string
  supplier_id?: string
  first_name: string
  last_name: string
  email?: string
  phone?: string
  mobile?: string
  job_title?: string
  department?: string
  is_primary?: boolean
  is_active?: boolean
  preferred_contact_method?: string
  notes?: string
  metadata_?: Record<string, unknown>
}

export interface UpdateContactRequest {
  first_name?: string
  last_name?: string
  email?: string
  phone?: string
  mobile?: string
  job_title?: string
  department?: string
  is_primary?: boolean
  is_active?: boolean
  preferred_contact_method?: string
  notes?: string
  metadata_?: Record<string, unknown>
}

export interface CreateLeadRequest {
  assigned_to?: string
  company_name: string
  contact_name: string
  email?: string
  phone?: string
  source?: LeadSource
  status?: Exclude<LeadStatus, "converted">
  score?: number
  industry?: string
  company_size?: string
  notes?: string
  metadata_?: Record<string, unknown>
}

// `status` excludes "converted": the backend rejects it here and on
// update -- conversion only happens through convertLead(), which is the
// only path that also creates the linked Customer.
export interface UpdateLeadRequest {
  assigned_to?: string
  company_name?: string
  contact_name?: string
  email?: string
  phone?: string
  source?: LeadSource
  status?: Exclude<LeadStatus, "converted">
  score?: number
  industry?: string
  company_size?: string
  notes?: string
  metadata_?: Record<string, unknown>
}

export interface CreateOpportunityRequest {
  customer_id?: string
  assigned_to?: string
  name: string
  description?: string
  stage?: OpportunityStage
  value?: number
  probability?: number
  expected_close_date?: string
  metadata_?: Record<string, unknown>
}

export interface UpdateOpportunityRequest {
  customer_id?: string
  assigned_to?: string
  name?: string
  description?: string
  stage?: OpportunityStage
  value?: number
  probability?: number
  expected_close_date?: string
  loss_reason?: string
  metadata_?: Record<string, unknown>
}

// Bodies for the dedicated opportunity-transition endpoints -- these are
// sent as the JSON request body of POST /opportunities/{id}/win|lose,
// not as query parameters.
export interface OpportunityWinRequest {
  actual_close_date?: string
}

export interface OpportunityLoseRequest {
  loss_reason: string
  actual_close_date?: string
}

// customer_id/supplier_id/lead_id/opportunity_id: exactly one must be
// set (ck_communications_exactly_one_parent); contact_id is a separate,
// optional pointer to who was actually spoken to.
export interface CreateCommunicationRequest {
  customer_id?: string
  supplier_id?: string
  lead_id?: string
  opportunity_id?: string
  contact_id?: string
  communication_type: CommunicationType
  direction?: CommunicationDirection
  subject?: string
  content?: string
  scheduled_at?: string
  occurred_at?: string
  duration?: number
  metadata_?: Record<string, unknown>
}

// customer_id/lead_id/opportunity_id: exactly one must be set
// (ck_activities_exactly_one_parent).
export interface CreateActivityRequest {
  customer_id?: string
  lead_id?: string
  opportunity_id?: string
  assigned_to?: string
  activity_type: ActivityType
  subject: string
  description?: string
  status?: ActivityStatus
  priority?: ActivityPriority
  due_date?: string
  metadata_?: Record<string, unknown>
}

export interface UpdateActivityRequest {
  assigned_to?: string
  subject?: string
  description?: string
  status?: ActivityStatus
  priority?: ActivityPriority
  due_date?: string
  metadata_?: Record<string, unknown>
}

// Body for POST /activities/{id}/complete.
export interface ActivityCompleteRequest {
  completed_at?: string
}

// customer_id/lead_id/opportunity_id/contact_id: exactly one must be set
// (ck_notes_exactly_one_parent).
export interface CreateNoteRequest {
  customer_id?: string
  lead_id?: string
  opportunity_id?: string
  contact_id?: string
  title?: string
  content: string
  is_private?: boolean
  pinned?: boolean
  metadata_?: Record<string, unknown>
}

export interface UpdateNoteRequest {
  title?: string
  content?: string
  is_private?: boolean
  pinned?: boolean
  metadata_?: Record<string, unknown>
}

// ===== Group Request Types =====
export interface CreateGroupRequest {
  name: string
  description?: string
  is_active?: boolean
  metadata_?: Record<string, unknown>
}

export interface UpdateGroupRequest {
  name?: string
  description?: string
  is_active?: boolean
  metadata_?: Record<string, unknown>
}

// ===== Customer Segment Request Types =====
export interface CreateCustomerSegmentRequest {
  name: string
  description?: string
  criteria: CustomerSegmentCriteria
  is_active?: boolean
  metadata_?: Record<string, unknown>
}

export interface UpdateCustomerSegmentRequest {
  name?: string
  description?: string
  criteria?: CustomerSegmentCriteria
  is_active?: boolean
  metadata_?: Record<string, unknown>
}