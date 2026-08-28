import { ROUTES } from "@/lib/constants"

export const IDENTITY_ROUTES = {
  LOGIN: ROUTES.LOGIN,
  REGISTER: ROUTES.REGISTER,
  FORGOT_PASSWORD: ROUTES.FORGOT_PASSWORD,
  RESET_PASSWORD: ROUTES.RESET_PASSWORD,
  VERIFY_EMAIL: ROUTES.VERIFY_EMAIL,
  VERIFY_PHONE: ROUTES.VERIFY_PHONE,
} as const

export const AUTH_ERRORS = {
  INVALID_CREDENTIALS: "Invalid email, phone number, or password",
  ACCOUNT_INACTIVE: "Account is not active",
  ACCOUNT_SUSPENDED: "Account is suspended",
  EMAIL_NOT_VERIFIED: "Email not verified",
  PHONE_NOT_VERIFIED: "Phone number not verified",
  TOKEN_EXPIRED: "Token has expired",
  TOKEN_INVALID: "Invalid token",
  PASSWORD_MISMATCH: "Passwords do not match",
  EMAIL_EXISTS: "A user with this email already exists",
  PHONE_EXISTS: "A user with this phone number already exists",
} as const

export const PASSWORD_REQUIREMENTS = [
  "At least 8 characters long",
  "Contains at least one uppercase letter",
  "Contains at least one lowercase letter",
  "Contains at least one number",
  "Contains at least one special character",
] as const