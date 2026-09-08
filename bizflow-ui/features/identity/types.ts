// ===== Request Types =====
export interface LoginRequest {
  identifier: string
  password: string
}

export interface RegisterRequest {
  email?: string
  phone_number?: string
  password: string
  full_name?: string
}

export interface RefreshTokenRequest {
  refresh_token: string
}

export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

export interface ForgotPasswordRequest {
  identifier: string
}

export interface ResetPasswordRequest {
  token: string
  new_password: string
}

export interface VerifyPhoneRequest {
  phone_number: string
}

export interface ConfirmPhoneRequest {
  phone_number: string
  code: string
}

export interface VerifyEmailRequest {
  token: string
}

// ===== Response Types =====
export interface User {
  id: string
  email: string | null
  phone_number: string | null
  full_name: string | null
  avatar_url: string | null
  status: string
  role?: string | null
  is_superuser: boolean
  email_verified_at: string | null
  phone_verified_at: string | null
  phone_verification_status: string
  last_login_at: string | null
  created_at: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  login_method?: string | null
  user?: User | null
}

export interface TokenRefreshResponse {
  access_token: string
  refresh_token: string | null
  token_type: string
  expires_in: number
}

export interface RegisterResponse {
  id: string
  user_id?: string
  email: string | null
  phone_number: string | null
  full_name: string | null
  avatar_url?: string | null
  status: string
  is_superuser?: boolean
  email_verified_at?: string | null
  phone_verified_at?: string | null
  phone_verification_status?: string | null
  created_at: string
  verification_info?: {
    phone_number: string
    expires_in_seconds: number
    code?: string | null
    verification_code?: string
  }
}

export interface AuthStatusResponse {
  authenticated: boolean
  user: User | null
  login_method?: string | null
}

export interface ForgotPasswordResponse {
  message: string
  reset_token?: string | null
  method?: string | null
}

export interface VerifyPhoneResponse {
  message: string
  phone_number: string
  expires_in_seconds: number
  code?: string | null
  verification_code?: string
}

export interface ConfirmPhoneResponse {
  message: string
  phone_number: string
  expires_in_seconds: number
  verified?: boolean
}
