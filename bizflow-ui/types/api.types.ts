// ===== API Response Wrapper =====
export interface APIResponse<T> {
  success: boolean
  data: T
  message: string | null
}

export interface ErrorResponse {
  success: false
  error: string
  message: string
  details: Record<string, unknown> | null
}

// ===== Pagination =====
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
  has_next: boolean
  has_prev: boolean
}

export interface PaginationParams {
  page?: number
  page_size?: number
}

// ===== Auth =====
export interface LoginRequest {
  identifier: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  login_method: string
}

export interface RegisterRequest {
  email?: string
  phone_number?: string
  password: string
  full_name?: string
}

export interface RegisterResponse {
  id: string
  email: string | null
  phone_number: string | null
  full_name: string | null
  status: string
  created_at: string
}

export interface User {
  id: string
  email: string | null
  phone_number: string | null
  full_name: string | null
  avatar_url: string | null
  status: string
  is_superuser: boolean
  email_verified_at: string | null
  phone_verified_at: string | null
  phone_verification_status: string
  last_login_at: string | null
  created_at: string
}

// ===== Organization =====
export interface Organization {
  id: string
  name: string
  slug: string
  description: string | null
  logo_url: string | null
  status: string
  settings: Record<string, unknown> | null
  subscription_plan: string | null
  subscription_expires_at: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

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
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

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
  metadata: Record<string, unknown> | null
  created_at: string
  updated_at: string
}