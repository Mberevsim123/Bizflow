import { z } from "zod"

// Adjust the filename here if your constants file isn't literally
// named constants.ts — the relative path (not an alias) is confirmed
// correct though: organization_store.ts imports sibling files in this
// feature folder via "@/features/organization/...", while api.ts and
// hooks.ts (which live inside the folder) use relative "./..." — this
// file lives alongside them, so it follows the same relative pattern.
import { ORGANIZATION_LIMITS } from "./constants"

// ===== Organization Schemas =====
export const createOrganizationSchema = z.object({
  name: z
    .string()
    .min(2, "Organization name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Organization name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  slug: z
    .string()
    .min(2, "Slug must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_SLUG_LENGTH, `Slug must be at most ${ORGANIZATION_LIMITS.MAX_SLUG_LENGTH} characters`)
    .optional(),
  description: z
    .string()
    .max(ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH, `Description must be at most ${ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH} characters`)
    .optional(),
  settings: z.record(z.unknown()).optional(),
})

export type CreateOrganizationFormValues = z.infer<typeof createOrganizationSchema>

export const updateOrganizationSchema = z.object({
  name: z
    .string()
    .min(2, "Organization name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Organization name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`)
    .optional(),
  description: z
    .string()
    .max(ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH, `Description must be at most ${ORGANIZATION_LIMITS.MAX_DESCRIPTION_LENGTH} characters`)
    .optional(),
  logo_url: z.string().url("Invalid URL").optional().or(z.literal("")),
  status: z.enum(["active", "inactive", "suspended", "trial", "cancelled"]).optional(),
  settings: z.record(z.unknown()).optional(),
})

export type UpdateOrganizationFormValues = z.infer<typeof updateOrganizationSchema>

// ===== Branch Schemas =====
export const createBranchSchema = z.object({
  name: z
    .string()
    .min(2, "Branch name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Branch name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  code: z
    .string()
    .min(2, "Branch code must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_BRANCH_CODE_LENGTH, `Branch code must be at most ${ORGANIZATION_LIMITS.MAX_BRANCH_CODE_LENGTH} characters`),
  address_line1: z.string().optional(),
  address_line2: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  country: z.string().max(2, "Country code must be 2 characters").optional(),
  postal_code: z.string().optional(),
  phone_number: z.string().optional(),
  email: z.string().email("Invalid email").optional().or(z.literal("")),
  is_headquarters: z.boolean().default(false),
  // Renamed from `metadata` to `metadata_` to match the backend
  // (BranchCreateRequest.metadata_) and the frontend Branch/
  // CreateBranchRequest types — `metadata` is reserved on SQLAlchemy's
  // declarative Base, so the ORM column is named metadata_ to avoid
  // the collision, and that naming was threaded through the API and
  // TS types. Using `metadata` here meant this field was silently
  // dropped on submit; Pydantic ignores unrecognized keys rather than
  // erroring, so the failure was invisible.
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
    .min(2, "Warehouse name must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_NAME_LENGTH, `Warehouse name must be at most ${ORGANIZATION_LIMITS.MAX_NAME_LENGTH} characters`),
  code: z
    .string()
    .min(2, "Warehouse code must be at least 2 characters")
    .max(ORGANIZATION_LIMITS.MAX_WAREHOUSE_CODE_LENGTH, `Warehouse code must be at most ${ORGANIZATION_LIMITS.MAX_WAREHOUSE_CODE_LENGTH} characters`),
  branch_id: z.string().uuid("Invalid branch ID").optional(),
  type: z.string().default("physical"),
  address_line1: z.string().optional(),
  address_line2: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  country: z.string().max(2, "Country code must be 2 characters").optional(),
  postal_code: z.string().optional(),
  is_default: z.boolean().default(false),
  // See createBranchSchema.metadata_ note above — same rename, same reason.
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
    email: z.string().email("Invalid email").optional().or(z.literal("")),
    phone_number: z.string().optional(),
    // See the Membership Schemas note above — same reasoning.
    role: roleCodeSchema,
    message: z.string().max(500, "Message must be less than 500 characters").optional(),
  })
  .refine((data) => data.email || data.phone_number, {
    message: "Either email or phone number is required",
    path: ["email"],
  })

export type InviteFormValues = z.infer<typeof inviteSchema>