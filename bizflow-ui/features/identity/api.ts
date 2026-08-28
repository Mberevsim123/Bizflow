import { apiClient } from "@/lib/api-client"
import type {
  LoginRequest,
  LoginResponse,
  RegisterRequest,
  RegisterResponse,
  RefreshTokenRequest,
  ChangePasswordRequest,
  ForgotPasswordRequest,
  ForgotPasswordResponse,
  ResetPasswordRequest,
  VerifyPhoneRequest,
  VerifyPhoneResponse,
  ConfirmPhoneRequest,
  ConfirmPhoneResponse,
  VerifyEmailRequest,
  AuthStatusResponse,
} from "./types"
import type { User } from "@/types/api.types"

const BASE_PATH = "/auth"

// ===== Auth API Calls =====

export async function login(data: LoginRequest): Promise<LoginResponse> {
  const response = await apiClient.post(`${BASE_PATH}/login`, data)
  return response.data.data
}

export async function register(data: RegisterRequest): Promise<RegisterResponse> {
  const response = await apiClient.post(`${BASE_PATH}/register`, data)
  return response.data.data
}

export async function refreshToken(data: RefreshTokenRequest): Promise<{ access_token: string }> {
  const response = await apiClient.post(`${BASE_PATH}/refresh`, data)
  return response.data.data
}

export async function logout(refresh_token: string): Promise<void> {
  await apiClient.post(`${BASE_PATH}/logout`, { refresh_token })
}

export async function getMe(): Promise<User> {
  const response = await apiClient.get(`${BASE_PATH}/me`)
  return response.data.data
}

export async function getAuthStatus(): Promise<AuthStatusResponse> {
  const response = await apiClient.get(`${BASE_PATH}/status`)
  return response.data.data
}

export async function changePassword(data: ChangePasswordRequest): Promise<void> {
  await apiClient.post(`${BASE_PATH}/change-password`, data)
}

export async function forgotPassword(data: ForgotPasswordRequest): Promise<ForgotPasswordResponse> {
  const response = await apiClient.post(`${BASE_PATH}/password-reset`, data)
  return response.data.data
}

export async function resetPassword(data: ResetPasswordRequest): Promise<void> {
  await apiClient.post(`${BASE_PATH}/password-reset/confirm`, data)
}

export async function sendPhoneVerification(data: VerifyPhoneRequest): Promise<VerifyPhoneResponse> {
  const response = await apiClient.post(`${BASE_PATH}/verify/phone/send`, data)
  return response.data.data
}

export async function confirmPhoneVerification(data: ConfirmPhoneRequest): Promise<ConfirmPhoneResponse> {
  const response = await apiClient.post(`${BASE_PATH}/verify/phone/confirm`, data)
  return response.data.data
}

export async function verifyEmail(data: VerifyEmailRequest): Promise<void> {
  await apiClient.post(`${BASE_PATH}/verify/email`, data)
}