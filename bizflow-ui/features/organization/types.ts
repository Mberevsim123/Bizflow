// ===== Organization Types =====

export interface Organization {
  id: string
  name: string
  slug: string
  description: string | null
  logo_url: string | null
  status: OrganizationStatus
  settings: Record<string, unknown> | null
  subscription_plan: string | null
  subscription_expires_at: string | null
  business_scope_id: string
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface OrganizationDetail extends Organization {
  memberships: Membership[]
  branches: Branch[]
  warehouses: Warehouse[]
}

export type OrganizationStatus = "active" | "inactive" | "suspended" | "trial" | "cancelled"

// ===== Branch Types =====

export interface Branch {
  id: string
  organization_id: string
  name: string
  code: string
  address_line1: string | null
  address_line2: string | null
  city: string | null
  state: string | null
  country: string | null
  postal_code: string | null
  phone_number: string | null
  email: string | null
  is_headquarters: boolean
  is_active: boolean
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Warehouse Types =====

export interface Warehouse {
  id: string
  organization_id: string
  branch_id: string | null
  name: string
  code: string
  type: string
  address_line1: string | null
  address_line2: string | null
  city: string | null
  state: string | null
  country: string | null
  postal_code: string | null
  is_active: boolean
  is_default: boolean
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

// ===== Membership Types =====

export interface Membership {
  id: string
  user_id: string
  organization_id: string
  role: MembershipRole | null
  is_active: boolean
  invited_by: string | null
  invited_at: string | null
  accepted_at: string | null
  joined_at: string | null
  metadata_: Record<string, unknown> | null
  created_at: string
  updated_at: string
  user_email?: string
  user_full_name?: string
}

export interface MembershipWithUser extends Membership {
  user: {
    id: string
    email: string | null
    phone_number: string | null
    full_name: string | null
    avatar_url: string | null
  } | null
}

export type MembershipRole = "owner" | "admin" | "manager" | "member" | "viewer" | (string & {})

// ===== Invitation Types =====

export interface InviteRequest {
  email?: string
  phone_number?: string
  role: MembershipRole
  message?: string
}

export interface InviteResponse {
  message: string
  invitation_id: string | null
  user_exists: boolean
  user_id: string | null
}

// ===== Request/Response Types =====

export interface CreateOrganizationRequest {
  name: string
  slug?: string
  description?: string
  settings?: Record<string, unknown>
}

export interface UpdateOrganizationRequest {
  name?: string
  description?: string
  logo_url?: string
  status?: OrganizationStatus
  settings?: Record<string, unknown>
}

export interface CreateBranchRequest {
  name: string
  code: string
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  phone_number?: string
  email?: string
  is_headquarters?: boolean
  metadata_?: Record<string, unknown>
}

export interface UpdateBranchRequest {
  name?: string
  code?: string
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  phone_number?: string
  email?: string
  is_headquarters?: boolean
  is_active?: boolean
  metadata_?: Record<string, unknown>
}

export interface CreateWarehouseRequest {
  name: string
  code: string
  branch_id?: string
  type?: string
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  is_default?: boolean
  metadata_?: Record<string, unknown>
}

export interface UpdateWarehouseRequest {
  name?: string
  code?: string
  branch_id?: string
  type?: string
  address_line1?: string
  address_line2?: string
  city?: string
  state?: string
  country?: string
  postal_code?: string
  is_active?: boolean
  is_default?: boolean
  metadata_?: Record<string, unknown>
}

export interface CreateMembershipRequest {
  user_id: string
  role: MembershipRole
}

export interface UpdateMembershipRequest {
  role: MembershipRole
}
