"""BizFlow Access module DTOs and Pydantic schemas.

Provides data validation and serialization for:
- Permission queries and listings
- Role creation, updates, and detail views
- User role assignments (including bootstrap traceability)
- Authorization checks and policy evaluation DTOs
"""

from __future__ import annotations

import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.common.utils import utc_now
from app.modules.access.models import RoleType, ScopeType

# Regex matching canonical permission format: module.resource.action
PERMISSION_CODE_REGEX = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+){2,3}$")
# Regex matching role codes: alphanumeric with underscores or hyphens
ROLE_CODE_REGEX = re.compile(r"^[a-z0-9_-]+$")


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value cannot be blank")
    return cleaned


def _strip_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _require_tz_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value


# ===== Permission Schemas =====


class PermissionResponse(BaseModel):
    """Response schema for permission entity data."""

    id: UUID
    code: str = Field(..., description="Canonical permission code, e.g. 'org.organization.read'")
    module: str = Field(..., description="Owning business module name")
    resource: str = Field(..., description="Target business resource")
    action: str = Field(..., description="Action capability granted")
    description: str | None = Field(None, description="Human-readable capability description")
    is_managed: bool = Field(..., description="True if platform-managed permission definition")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PermissionListResponse(BaseModel):
    """Paginated permission listing response."""

    items: list[PermissionResponse]
    total: int = Field(..., ge=0)


# ===== Role Request Schemas =====


class RoleCreateRequest(BaseModel):
    """Schema for creating a custom organization role via API.

    Note: organization_id is supplied via route path / auth context.
    Role type is defaulted to ORGANIZATION by service layer for user endpoints.
    """

    code: str = Field(..., min_length=2, max_length=100, description="Unique role identifier code, e.g. 'sales_manager'")
    name: str = Field(..., min_length=2, max_length=150, description="Human-readable role name")
    description: str | None = Field(None, max_length=500, description="Optional role description")
    permission_codes: list[str] = Field(
        default_factory=list,
        description="List of canonical permission codes (e.g. ['org.organization.read']) to assign to this role"
    )

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        """Validate and normalize role code."""
        normalized = value.strip().lower()
        if not ROLE_CODE_REGEX.match(normalized):
            raise ValueError("Role code must contain only lowercase alphanumeric characters, underscores, or hyphens.")
        return normalized

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        return _strip_optional(value)

    @field_validator("permission_codes")
    @classmethod
    def validate_permission_codes(cls, codes: list[str]) -> list[str]:
        """Validate format of requested permission codes."""
        normalized_codes = []
        for code in codes:
            norm = code.strip().lower()
            if not PERMISSION_CODE_REGEX.match(norm):
                raise ValueError(f"Invalid permission code format: '{code}'. Expected 'module.resource.action'.")
            normalized_codes.append(norm)
        return sorted(set(normalized_codes))


class RoleUpdateRequest(BaseModel):
    """Schema for updating an existing organization role."""

    name: str | None = Field(None, min_length=2, max_length=150, description="Updated role name")
    description: str | None = Field(None, max_length=500, description="Updated role description")
    is_active: bool | None = Field(None, description="Enable or disable role")
    permission_codes: list[str] | None = Field(
        None,
        description="Replacement list of canonical permission codes"
    )

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        return _strip_optional(value)

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        return _strip_optional(value)

    @field_validator("permission_codes")
    @classmethod
    def validate_permission_codes(cls, codes: list[str] | None) -> list[str] | None:
        """Validate format of requested permission codes if provided."""
        if codes is None:
            return None
        normalized_codes = []
        for code in codes:
            norm = code.strip().lower()
            if not PERMISSION_CODE_REGEX.match(norm):
                raise ValueError(f"Invalid permission code format: '{code}'. Expected 'module.resource.action'.")
            normalized_codes.append(norm)
        return sorted(set(normalized_codes))


# ===== Role Assignment Request Schemas =====


class RoleAssignmentCreateRequest(BaseModel):
    """Schema for assigning a role to a user within an organization context.

    Note: organization_id is resolved from route context / tenant boundary.
    """

    user_id: UUID = Field(..., description="Target user UUID")
    role_id: UUID = Field(..., description="Role UUID to assign")
    scope_type: ScopeType = Field(ScopeType.ORGANIZATION, description="Scope tier of assignment")
    scope_id: UUID | None = Field(None, description="Target resource UUID for granular scopes (Branch, Warehouse, etc.)")
    expires_at: datetime | None = Field(None, description="Optional UTC expiration timestamp for temporal access")

    @model_validator(mode="after")
    def validate_scope_target(self) -> "RoleAssignmentCreateRequest":
        """Validate scope_id presence according to scope_type."""
        if self.scope_type == ScopeType.ORGANIZATION and self.scope_id is not None:
            raise ValueError("ORGANIZATION scope requires scope_id to be None.")
        if self.scope_type != ScopeType.ORGANIZATION and self.scope_id is None:
            raise ValueError(f"{self.scope_type.value.upper()} scope requires a non-null scope_id.")
        return self

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v: datetime | None) -> datetime | None:
        """Ensure expiration timestamp is in the future."""
        if v is not None:
            v = _require_tz_aware(v)
            if v <= utc_now():
                raise ValueError("Role assignment expiration timestamp (expires_at) must be in the future.")
        return v


# ===== Role Response Schemas =====


class RoleResponse(BaseModel):
    """Response schema for basic role details."""

    id: UUID
    code: str
    name: str
    description: str | None
    role_type: RoleType
    organization_id: UUID | None
    is_managed: bool = Field(..., description="True if system/seeded role protected from deletion")
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoleDetailResponse(RoleResponse):
    """Detailed role response including resolved permission definitions."""

    permissions: list[PermissionResponse] = Field(default_factory=list)
    permission_codes: list[str] = Field(
        default_factory=list,
        description="Flattened list of canonical permission codes attached to this role"
    )


class RoleListResponse(BaseModel):
    """Paginated list of roles."""

    items: list[RoleResponse]
    total: int = Field(..., ge=0)


# ===== Role Assignment Response Schemas =====


class RoleAssignmentResponse(BaseModel):
    """Response schema for user role assignment entity."""

    id: UUID
    user_id: UUID
    role_id: UUID
    organization_id: UUID
    scope_type: ScopeType
    scope_id: UUID | None
    is_active: bool
    is_effective: bool = Field(..., description="Evaluated lifecycle state (active, unrevoked, unexpired)")
    is_system_bootstrap: bool = Field(..., description="True if created by platform bootstrapping (e.g., initial owner setup)")
    granted_by: UUID | None
    expires_at: datetime | None
    revoked_at: datetime | None
    revoked_by: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoleAssignmentDetailResponse(RoleAssignmentResponse):
    """Detailed assignment response containing embedded role and permissions."""

    role: RoleDetailResponse


class RoleAssignmentListResponse(BaseModel):
    """Paginated list of role assignments."""

    items: list[RoleAssignmentResponse]
    total: int = Field(..., ge=0)


# ===== Authorization Check Schemas =====


class PermissionCheckRequest(BaseModel):
    """Schema for evaluating an explicit authorization check."""

    user_id: UUID = Field(..., description="Target user UUID")
    permission_code: str = Field(..., description="Canonical permission code string, e.g. 'org.organization.read'")
    scope_type: ScopeType = Field(ScopeType.ORGANIZATION, description="Scope tier being accessed")
    scope_id: UUID | None = Field(None, description="Resource UUID for granular scope check")

    @field_validator("permission_code")
    @classmethod
    def validate_permission_code(cls, value: str) -> str:
        """Validate permission code format."""
        normalized = value.strip().lower()
        if not PERMISSION_CODE_REGEX.match(normalized):
            raise ValueError("Invalid permission code format. Expected 'module.resource.action'.")
        return normalized

    @model_validator(mode="after")
    def validate_scope_target(self) -> "PermissionCheckRequest":
        """Validate scope_id presence according to scope_type."""
        if self.scope_type == ScopeType.ORGANIZATION and self.scope_id is not None:
            raise ValueError("ORGANIZATION scope requires scope_id to be None.")
        if self.scope_type != ScopeType.ORGANIZATION and self.scope_id is None:
            raise ValueError(f"{self.scope_type.value.upper()} scope requires a non-null scope_id.")
        return self


class PermissionCheckResponse(BaseModel):
    """Response schema for authorization check result."""

    allowed: bool = Field(..., description="True if request is authorized, False otherwise")
    user_id: UUID
    organization_id: UUID
    permission_code: str
    scope_type: ScopeType
    scope_id: UUID | None = None
