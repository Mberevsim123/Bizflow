import { z } from "zod"
import { ORGANIZATION_LIMITS } from "./constants"

const e164PhoneSchema = z
  .string()
  .transform((value) => {
    const cleaned = value.trim().replace(/[\s\-()]/g, "")
    if (!cleaned) return undefined
    return cleaned.startsWith("+") ? cleaned : `+${cleaned}`
  })
  .pipe(z.string().regex(/^\+[1-9]\d{6,14}$/, "Phone number must be in E.164 format").optional())

const trimOptional = z
  .string()
  .transform((value) => {
    const trimmed = value.trim()
    return trimmed.length > 0 ? trimmed : undefined
  })
  .optional()

const optionalEmail = z
  .string()
  .transform((value) => {
    const trimmed = value.trim()
    return trimmed.length > 0 ? trimmed : undefined
  })
  .pipe(z.string().email("Invalid email").optional())

const optionalUrl = z
  .string()
  .transform((value) => {
    const trimmed = value.trim()
    return trimmed.length > 0 ? trimmed : undefined
  })
  .pipe(z.string().url("Invalid URL").optional())

const countryCodeSchema = z
  .string()
  .transform((value) => {
    const trimmed = value.trim().toUpperCase()
    return trimmed.length > 0 ? trimmed : undefined
  })
  .pipe(z.string().length(2, "Country code must be 2 characters").optional())

const codeSchema = (label: string, maxLength: number) =>
  z
    .string()
    .trim()
    .min(1, `${label} is required`)
    .transform((value) => value.toUpperCase())
    .pipe(
      z
        .string()
        .min(2, `${label} must be at least 2 characters`)
        .max(maxLength, `${label} must be at most ${maxLength} characters`)
        .regex(/^[A-Z0-9_-]+$/, `${label} can contain letters, numbers, underscores, or hyphens`)
    )

// ===== Organization Schemas =====
export const createOrganizationSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, "Organization name is required")
    .min(2, "Organization name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Organization name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  slug: trimOptional.pipe(
    z
      .string()
      .min(2, "Slug must be at least 2 characters")
      .max(ORGANIZATION_LIMITS.MAX_SLUG_LENGTH, `Slug must be at most ${ORGANIZATION_LIMITS.MAX_SLUG_LENGTH} characters`)
      .regex(/^[a-z0-9-]+$/, "Slug can contain lowercase letters, numbers, and hyphens")
      .optional()
  ),
  description: trimOptional.pipe(
    z
      .string()
      .max(ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH, `Description must be at most ${ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH} characters`)
      .optional()
  ),
  settings: z.record(z.unknown()).optional(),
})

export type CreateOrganizationFormValues = z.infer<typeof createOrganizationSchema>

export const updateOrganizationSchema = z.object({
  name: trimOptional.pipe(
    z
      .string()
      .min(2, "Organization name must be at least 2 characters")
      .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Organization name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`)
      .optional()
  ),
  description: trimOptional.pipe(
    z
      .string()
      .max(ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH, `Description must be at most ${ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH} characters`)
      .optional()
  ),
  logo_url: optionalUrl,
  status: z.enum(["active", "inactive", "suspended", "trial", "cancelled"]).optional(),
  settings: z.record(z.unknown()).optional(),
})

export type UpdateOrganizationFormValues = z.infer<typeof updateOrganizationSchema>

// ===== Branch Schemas =====
export const createBranchSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, "Branch name is required")
    .min(2, "Branch name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Branch name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  code: codeSchema("Branch code", ORGANIZATION_LIMITS.MAX_BRANCH_CODE_LENGTH),
  address_line1: trimOptional,
  address_line2: trimOptional,
  city: trimOptional,
  state: trimOptional,
  country: countryCodeSchema,
  postal_code: trimOptional,
  phone_number: trimOptional,
  email: optionalEmail,
  is_headquarters: z.boolean().default(false),
  metadata_: z.record(z.unknown()).optional(),
})

export type CreateBranchFormValues = z.infer<typeof createBranchSchema>

export const updateBranchSchema = createBranchSchema.partial().extend({
  is_active: z.boolean().optional(),
})

export type UpdateBranchFormValues = z.infer<typeof updateBranchSchema>

// ===== Warehouse Schemas =====
export const createWarehouseSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, "Warehouse name is required")
    .min(2, "Warehouse name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Warehouse name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  code: codeSchema("Warehouse code", ORGANIZATION_LIMITS.MAX_WAREHOUSE_CODE_LENGTH),
  branch_id: z.string().uuid("Invalid branch ID").optional().or(z.literal("").transform(() => undefined)),
  type: z.enum(["physical", "virtual", "drop-ship"]).default("physical"),
  address_line1: trimOptional,
  address_line2: trimOptional,
  city: trimOptional,
  state: trimOptional,
  country: countryCodeSchema,
  postal_code: trimOptional,
  is_default: z.boolean().default(false),
  metadata_: z.record(z.unknown()).optional(),
})

export type CreateWarehouseFormValues = z.infer<typeof createWarehouseSchema>

export const updateWarehouseSchema = createWarehouseSchema.partial().extend({
  is_active: z.boolean().optional(),
})

export type UpdateWarehouseFormValues = z.infer<typeof updateWarehouseSchema>

// A role code, normalized to match the backend's own normalization
// (MembershipCreateRequest/MembershipUpdateRequest/InviteMemberRequest
// all lowercase+strip via a field_validator) so what the UI displays
// mid-form matches what actually gets sent and stored.
const roleCodeSchema = z
  .string()
  .min(1, "Role is required")
  .transform((value) => value.toLowerCase().trim())
  .refine((value) => /^[a-z0-9_-]+$/.test(value), {
    message: "Role code can contain lowercase letters, numbers, underscores, or hyphens",
  })

// ===== Membership Schemas =====
//
// `role` is NOT constrained to MEMBERSHIP_ROLES here. Roles are
// per-organization (AccessService.create_organization_role) — the
// backend resolves whatever code is submitted against that
// organization's actual roles (OrganizationService.resolve_role_id)
// and rejects unknown codes itself. Hardcoding a fixed enum here would
// reject legitimate organization-specific roles (e.g. "accountant")
// that the backend would otherwise accept. Use MEMBERSHIP_ROLES to
// seed a picker's default suggestions, not to validate the value.
export const createMembershipSchema = z.object({
  user_id: z.string().uuid("Invalid user ID"),
  role: roleCodeSchema,
})

export type CreateMembershipFormValues = z.infer<typeof createMembershipSchema>

export const updateMembershipSchema = z.object({
  role: roleCodeSchema,
})

export type UpdateMembershipFormValues = z.infer<typeof updateMembershipSchema>

// ===== Invite Schemas =====
export const inviteSchema = z
  .object({
    email: optionalEmail,
    phone_number: e164PhoneSchema,
    role: roleCodeSchema,
    message: z.string().max(500, "Message must be less than 500 characters").optional(),
  })
  .refine((data) => data.email || data.phone_number, {
    message: "Either email or phone number is required",
    path: ["email"],
  })

export type InviteFormValues = z.infer<typeof inviteSchema>
