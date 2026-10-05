/**
 * Access Module - Type Definitions
 * Matches backend Pydantic schemas exactly
 */

export enum ScopeType {
  ORGANIZATION = "organization",
  BRANCH = "branch",
  WAREHOUSE = "warehouse",
}

export enum RoleType {
  SYSTEM = "system",
  ORGANIZATION = "organization",
}

export interface Permission {
  id: string
  code: string
  module: string
  resource: string
  action: string
  description: string | null
  is_managed: boolean
  created_at: string
  updated_at: string
}

export interface PermissionListResponse {
  items: Permission[]
  total: number
}

export interface Role {
  id: string
  code: string
  name: string
  description: string | null
  role_type: RoleType
  organization_id: string | null
  is_managed: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface RoleDetail extends Role {
  permissions: Permission[]
}

export interface RoleListResponse {
  items: Role[]
  total: number
}

export interface RoleCreateRequest {
  code: string
  name: string
  description?: string | null
  permission_codes: string[]
}

export interface RoleUpdateRequest {
  name?: string | null
  description?: string | null
  is_active?: boolean | null
  permission_codes?: string[] | null
}

export interface RoleAssignment {
  id: string
  user_id: string
  role_id: string
  organization_id: string
  scope_type: ScopeType
  scope_id: string | null
  is_active: boolean
  is_effective: boolean
  is_system_bootstrap?: boolean
  granted_by: string | null
  expires_at: string | null
  revoked_at: string | null
  revoked_by: string | null
  created_at: string
  updated_at: string
}

export interface RoleAssignmentDetail extends RoleAssignment {
  role?: RoleDetail | null
}

export interface RoleAssignmentCreateRequest {
  user_id: string
  role_id: string
  scope_type?: ScopeType
  scope_id?: string | null
  expires_at?: string | null
}

export interface RoleAssignmentListResponse {
  items: Array<RoleAssignment | RoleAssignmentDetail>
  total: number
}

export interface PermissionCheckRequest {
  user_id: string
  permission_code: string
  scope_type?: ScopeType
  scope_id?: string | null
}

export interface PermissionCheckResponse {
  allowed: boolean
  user_id: string
  organization_id: string
  permission_code: string
  scope_type: ScopeType
  scope_id: string | null
}

export interface ListPermissionsParams {
  module?: string
  resource?: string
  limit?: number
  offset?: number
}

export interface ListRolesParams {
  include_system_roles?: boolean
  active_only?: boolean
  limit?: number
  offset?: number
}

export interface ListUserAssignmentsParams {
  active_only?: boolean
  limit?: number
  offset?: number
}
