/**
 * Access Module - Zod Validation Schemas
 * Matches backend Pydantic schemas exactly
 */

import { z } from "zod"
import { ScopeType, RoleType } from "./types"

export const PERMISSION_CODE_REGEX = /^[a-z0-9_]+(\.[a-z0-9_]+){2,3}$/
export const ROLE_CODE_REGEX = /^[a-z0-9_-]+$/

export const PermissionSchema = z.object({
  id: z.string().uuid(),
  code: z.string().regex(PERMISSION_CODE_REGEX),
  module: z.string(),
  resource: z.string(),
  action: z.string(),
  description: z.string().nullable(),
  is_managed: z.boolean(),
  created_at: z.string().datetime(),
  updated_at: z.string().datetime(),
})

export const PermissionListResponseSchema = z.object({
  items: z.array(PermissionSchema),
  total: z.number().min(0),
})

export const RoleCreateRequestSchema = z
  .object({
    code: z
      .string()
      .min(2)
      .max(100)
      .regex(ROLE_CODE_REGEX, "Role code must contain only lowercase alphanumeric characters, underscores, or hyphens"),
    name: z.string().min(2).max(150),
    description: z.string().max(500).nullable().optional(),
    permission_codes: z
      .array(z.string().regex(PERMISSION_CODE_REGEX))
      .default([]),
  })
  .transform((data) => ({
    ...data,
    code: data.code.toLowerCase().trim(),
    permission_codes: [...new Set(data.permission_codes.map((c) => c.toLowerCase().trim()))],
  }))

export const RoleUpdateRequestSchema = z
  .object({
    name: z.string().min(2).max(150).nullable().optional(),
    description: z.string().max(500).nullable().optional(),
    is_active: z.boolean().nullable().optional(),
    permission_codes: z
      .array(z.string().regex(PERMISSION_CODE_REGEX))
      .nullable()
      .optional()
      .transform((codes) => (codes ? [...new Set(codes.map((c) => c.toLowerCase().trim()))] : null)),
  })
  .refine(
    (data) => Object.values(data).some((v) => v !== undefined && v !== null),
    { message: "At least one field must be provided for update" }
  )

  export const RoleFormSchema = z.object({
    code: z
      .string()
      .optional()
      .refine((val) => !val || ROLE_CODE_REGEX.test(val), {
        message: "Role code must contain only lowercase alphanumeric characters, underscores, or hyphens",
      }),
    name: z.string().min(2).max(150),
    description: z.string().max(500).nullable().optional(),
    is_active: z.boolean().nullable().optional(),
    permission_codes: z.array(z.string()).default([]),
  })

export const RoleSchema = z.object({
  id: z.string().uuid(),
  code: z.string(),
  name: z.string(),
  description: z.string().nullable(),
  role_type: z.nativeEnum(RoleType),
  organization_id: z.string().uuid().nullable(),
  is_managed: z.boolean(),
  is_active: z.boolean(),
  created_at: z.string().datetime(),
  updated_at: z.string().datetime(),
})

export const RoleDetailSchema = RoleSchema.extend({
  permissions: z.array(PermissionSchema),
})

export const RoleListResponseSchema = z.object({
  items: z.array(RoleSchema),
  total: z.number().min(0),
})

// Accepts either a full ISO datetime (what the API/backend sends and
// expects) or the bare `YYYY-MM-DDTHH:mm` shape that a native
// `<input type="datetime-local">` produces. Native datetime-local inputs
// never include seconds or a timezone offset, so `z.string().datetime()`
// alone rejects everything typed into that input control.
const DATETIME_LOCAL_REGEX = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/

const flexibleDatetimeSchema = z
  .string()
  .refine(
    (value) => z.string().datetime().safeParse(value).success || DATETIME_LOCAL_REGEX.test(value),
    { message: "Invalid datetime format" }
  )
  .transform((value) => (DATETIME_LOCAL_REGEX.test(value) ? new Date(value).toISOString() : value))

// Shared cross-field rule: non-organization scopes require a scope_id.
// Extracted so both the full request schema and the form-only schema
// (which omits role_id) can reuse the exact same business rule.
function requiresScopeIdForNonOrgScope(data: {
  scope_type: ScopeType
  scope_id?: string | null
}) {
  if (data.scope_type === ScopeType.ORGANIZATION) {
    return data.scope_id === undefined || data.scope_id === null
  }
  return data.scope_id !== undefined && data.scope_id !== null
}

// NOTE: no `as const` on `path` — Zod's `.refine()` expects a mutable
// `(string | number)[]`. A `readonly [...]` tuple here fails to match
// either refine() overload and produces a confusing "must be a type
// predicate" error on the unrelated first overload.
const scopeIdRefinementConfig = {
  message: "Non-organization scopes require a scope_id",
  path: ["scope_id"],
}

// Base object schema, kept separate from `.refine()` so `.omit()` /
// `.pick()` remain usable downstream (ZodEffects, the result of
// `.refine()`, does not support them).
const roleAssignmentBaseSchema = z.object({
  user_id: z.string().uuid(),
  role_id: z.string().uuid(),
  scope_type: z.nativeEnum(ScopeType).default(ScopeType.ORGANIZATION),
  scope_id: z.string().uuid().nullable().optional(),
  expires_at: flexibleDatetimeSchema
    .nullable()
    .optional()
    .refine(
      (date) => {
        if (!date) return true
        return new Date(date) > new Date()
      },
      { message: "Expiration timestamp must be in the future" }
    ),
})

export const RoleAssignmentCreateRequestSchema = roleAssignmentBaseSchema.refine(
  requiresScopeIdForNonOrgScope,
  scopeIdRefinementConfig
)

// Form-only variant: same shape as the create request minus role_id,
// which the UI supplies from route/context rather than a form field.
export const RoleAssignmentFormSchema = roleAssignmentBaseSchema
  .omit({ role_id: true })
  .refine(requiresScopeIdForNonOrgScope, scopeIdRefinementConfig)

export const RoleAssignmentSchema = z.object({
  id: z.string().uuid(),
  user_id: z.string().uuid(),
  role_id: z.string().uuid(),
  organization_id: z.string().uuid(),
  scope_type: z.nativeEnum(ScopeType),
  scope_id: z.string().uuid().nullable(),
  is_active: z.boolean(),
  is_effective: z.boolean(),
  granted_by: z.string().uuid().nullable(),
  expires_at: z.string().datetime().nullable(),
  revoked_at: z.string().datetime().nullable(),
  revoked_by: z.string().uuid().nullable(),
  created_at: z.string().datetime(),
  updated_at: z.string().datetime(),
})

export const RoleAssignmentListResponseSchema = z.object({
  items: z.array(RoleAssignmentSchema),
  total: z.number().min(0),
})

export const PermissionCheckRequestSchema = z
  .object({
    user_id: z.string().uuid(),
    permission_code: z.string().regex(PERMISSION_CODE_REGEX),
    scope_type: z.nativeEnum(ScopeType).default(ScopeType.ORGANIZATION),
    scope_id: z.string().uuid().nullable().optional(),
  })
  .refine(
    (data) => {
      if (data.scope_type === ScopeType.ORGANIZATION) {
        return data.scope_id === undefined || data.scope_id === null
      }
      return data.scope_id !== undefined && data.scope_id !== null
    },
    {
      message: "Non-organization scopes require a scope_id",
      path: ["scope_id"],
    }
  )
  .transform((data) => ({
    ...data,
    permission_code: data.permission_code.toLowerCase().trim(),
  }))

export const PermissionCheckResponseSchema = z.object({
  allowed: z.boolean(),
  user_id: z.string().uuid(),
  organization_id: z.string().uuid(),
  permission_code: z.string(),
  scope_type: z.nativeEnum(ScopeType),
  scope_id: z.string().uuid().nullable(),
})