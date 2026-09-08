import { z } from "zod"
import { emailSchema, passwordSchema, phoneSchema } from "@/lib/validations"

// ===== Helper to transform empty strings to undefined =====
const optionalEmail = z
  .string()
  .transform((val) => {
    const trimmed = val.trim().toLowerCase()
    return trimmed === "" ? undefined : trimmed
  })
  .pipe(emailSchema.optional())

const optionalPhone = z
  .string()
  .transform((val) => {
    const cleaned = val.trim().replace(/[\s\-()]/g, "")
    if (!cleaned) return undefined
    return cleaned.startsWith("+") ? cleaned : `+${cleaned}`
  })
  .pipe(phoneSchema.optional())

// ===== Login Schema =====
export const loginSchema = z.object({
  identifier: z.string().trim().min(1, "Email or phone number is required"),
  password: z.string().min(1, "Password is required"),
})

export type LoginFormValues = z.infer<typeof loginSchema>

// ===== Register Schema =====
export const registerSchema = z
  .object({
    email: optionalEmail,
    phone_number: optionalPhone,
    password: passwordSchema,
    full_name: z.string().trim().min(1, "Full name is required"),
    confirm_password: z.string().min(1, "Please confirm your password"),
    accept_terms: z.boolean().refine((val) => val === true, {
      message: "You must accept the terms and conditions",
    }),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  })
  .refine((data) => Boolean(data.email || data.phone_number), {
    message: "Either email or phone number is required",
    path: ["email"],
  })

export type RegisterFormValues = z.infer<typeof registerSchema>
export type RegisterFormInput = z.input<typeof registerSchema>

// ===== Forgot Password Schema =====
export const forgotPasswordSchema = z.object({
  identifier: z.string().trim().min(1, "Email or phone number is required"),
})

export type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>

// ===== Reset Password Schema =====
export const resetPasswordSchema = z
  .object({
    token: z.string().min(1, "Reset token is required"),
    new_password: passwordSchema,
    confirm_password: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  })

export type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>

// ===== Change Password Schema =====
export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Current password is required"),
    new_password: passwordSchema,
    confirm_password: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  })

export type ChangePasswordFormValues = z.infer<typeof changePasswordSchema>

// ===== Verify Phone Schema =====
export const verifyPhoneSchema = z.object({
  phone_number: phoneSchema,
})

export type VerifyPhoneFormValues = z.infer<typeof verifyPhoneSchema>

// ===== Confirm Phone Schema =====
export const confirmPhoneSchema = z.object({
  phone_number: phoneSchema,
  code: z
    .string()
    .min(4, "Verification code must be at least 4 digits")
    .max(8, "Verification code cannot exceed 8 digits"),
})

export type ConfirmPhoneFormValues = z.infer<typeof confirmPhoneSchema>

// ===== Verify Email Schema =====
export const verifyEmailSchema = z.object({
  token: z.string().trim().min(1, "Verification token is required"),
})

export type VerifyEmailFormValues = z.infer<typeof verifyEmailSchema>
