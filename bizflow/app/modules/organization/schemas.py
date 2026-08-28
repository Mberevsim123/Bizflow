"""Organization module Pydantic schemas for request/response validation."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.common.enums import OrganizationStatus


# ===== Request Schemas =====


class OrganizationCreateRequest(BaseModel):
    """Organization creation request schema."""

    name: str = Field(..., min_length=2, max_length=255, description="Organization name")
    slug: str | None = Field(None, min_length=2, max_length=100, description="URL-friendly identifier")
    description: str | None = Field(None, max_length=1000, description="Organization description")
    settings: dict[str, Any] | None = Field(None, description="Organization settings")

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        """Validate and normalize slug."""
        if value is None:
            return None
        slug = re.sub(r'[^a-zA-Z0-9-]', '', value.lower().replace(' ', '-'))
        if not slug:
            raise ValueError("Slug must contain at least one alphanumeric character")
        return slug


class OrganizationUpdateRequest(BaseModel):
    """Organization update request schema."""

    name: str | None = Field(None, min_length=2, max_length=255, description="Organization name")
    description: str | None = Field(None, max_length=1000, description="Organization description")
    logo_url: str | None = Field(None, max_length=512, description="Logo URL")
    status: OrganizationStatus | None = Field(None, description="Organization status")
    settings: dict[str, Any] | None = Field(None, description="Organization settings")


class BranchCreateRequest(BaseModel):
    """Branch creation request schema."""

    name: str = Field(..., min_length=2, max_length=255, description="Branch name")
    code: str = Field(..., min_length=2, max_length=20, description="Branch code")
    address_line1: str | None = Field(None, max_length=255, description="Street address")
    address_line2: str | None = Field(None, max_length=255, description="Street address line 2")
    city: str | None = Field(None, max_length=100, description="City")
    state: str | None = Field(None, max_length=100, description="State or province")
    country: str | None = Field(None, max_length=2, description="Country code (ISO 3166-1 alpha-2)")
    postal_code: str | None = Field(None, max_length=20, description="Postal code")
    phone_number: str | None = Field(None, max_length=20, description="Phone number")
    email: str | None = Field(None, max_length=255, description="Email address")
    is_headquarters: bool = Field(False, description="Is this the headquarters?")
    # NOTE: renamed from `metadata` to `metadata_` to match the frontend
    # request type (CreateBranchRequest.metadata_) and the presumed ORM
    # attribute name — `metadata` is reserved on SQLAlchemy's
    # declarative Base, so mapped columns commonly get a trailing
    # underscore to avoid the collision. Not yet confirmed against the
    # actual model; verify against organization/models.py.
    metadata_: dict[str, Any] | None = Field(None, description="Additional metadata")

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        """Validate and normalize code."""
        return value.strip().upper()

    @field_validator("country")
    @classmethod
    def validate_country(cls, value: str | None) -> str | None:
        """Validate country code."""
        if value:
            return value.strip().upper()
        return value


class BranchUpdateRequest(BaseModel):
    """Branch update request schema."""

    name: str | None = Field(None, min_length=2, max_length=255, description="Branch name")
    code: str | None = Field(None, min_length=2, max_length=20, description="Branch code")
    address_line1: str | None = Field(None, max_length=255, description="Street address")
    address_line2: str | None = Field(None, max_length=255, description="Street address line 2")
    city: str | None = Field(None, max_length=100, description="City")
    state: str | None = Field(None, max_length=100, description="State or province")
    country: str | None = Field(None, max_length=2, description="Country code")
    postal_code: str | None = Field(None, max_length=20, description="Postal code")
    phone_number: str | None = Field(None, max_length=20, description="Phone number")
    email: str | None = Field(None, max_length=255, description="Email address")
    is_headquarters: bool | None = Field(None, description="Is this the headquarters?")
    is_active: bool | None = Field(None, description="Is the branch active?")
    # See BranchCreateRequest.metadata_ note above.
    metadata_: dict[str, Any] | None = Field(None, description="Additional metadata")


class WarehouseCreateRequest(BaseModel):
    """Warehouse creation request schema."""

    name: str = Field(..., min_length=2, max_length=255, description="Warehouse name")
    code: str = Field(..., min_length=2, max_length=20, description="Warehouse code")
    branch_id: UUID | None = Field(None, description="Associated branch ID")
    type: str = Field("physical", description="Warehouse type (physical, virtual, drop-ship)")
    address_line1: str | None = Field(None, max_length=255, description="Street address")
    address_line2: str | None = Field(None, max_length=255, description="Street address line 2")
    city: str | None = Field(None, max_length=100, description="City")
    state: str | None = Field(None, max_length=100, description="State or province")
    country: str | None = Field(None, max_length=2, description="Country code")
    postal_code: str | None = Field(None, max_length=20, description="Postal code")
    is_default: bool = Field(False, description="Is this the default warehouse?")
    # See BranchCreateRequest.metadata_ note above.
    metadata_: dict[str, Any] | None = Field(None, description="Additional metadata")

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        """Validate and normalize code."""
        return value.strip().upper()


class WarehouseUpdateRequest(BaseModel):
    """Warehouse update request schema."""

    name: str | None = Field(None, min_length=2, max_length=255, description="Warehouse name")
    code: str | None = Field(None, min_length=2, max_length=20, description="Warehouse code")
    branch_id: UUID | None = Field(None, description="Associated branch ID")
    type: str | None = Field(None, description="Warehouse type")
    address_line1: str | None = Field(None, max_length=255, description="Street address")
    address_line2: str | None = Field(None, max_length=255, description="Street address line 2")
    city: str | None = Field(None, max_length=100, description="City")
    state: str | None = Field(None, max_length=100, description="State or province")
    country: str | None = Field(None, max_length=2, description="Country code")
    postal_code: str | None = Field(None, max_length=20, description="Postal code")
    is_active: bool | None = Field(None, description="Is the warehouse active?")
    is_default: bool | None = Field(None, description="Is this the default warehouse?")
    # See BranchCreateRequest.metadata_ note above.
    metadata_: dict[str, Any] | None = Field(None, description="Additional metadata")


class MembershipCreateRequest(BaseModel):
    """Membership creation request schema."""

    user_id: UUID = Field(..., description="User ID to add")
    role: str = Field("member", description="Role code in the organization")

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        """Normalize role to lowercase stripped string."""
        return value.lower().strip()


class MembershipUpdateRequest(BaseModel):
    """Membership update request schema."""

    role: str = Field(..., description="New role code")

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        """Normalize role to lowercase stripped string."""
        return value.lower().strip()


class InviteMemberRequest(BaseModel):
    """Member invitation request schema."""

    email: str | None = Field(None, description="Email address of the user to invite")
    phone_number: str | None = Field(None, description="Phone number of the user to invite")
    role: str = Field("member", description="Role code for the invited user")
    message: str | None = Field(None, max_length=500, description="Optional invitation message")

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        """Normalize role to lowercase stripped string."""
        return value.lower().strip()

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        """Normalize email to lowercase."""
        if value:
            return value.lower().strip()
        return value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value: str | None) -> str | None:
        """Validate and normalize phone number."""
        if not value:
            return value
        cleaned = re.sub(r'[^\d+]', '', value.strip())
        if not cleaned.startswith('+'):
            cleaned = '+' + cleaned
        return cleaned


# ===== Response Schemas =====


class OrganizationResponse(BaseModel):
    """Organization response schema."""

    id: UUID
    name: str
    slug: str
    description: str | None
    logo_url: str | None
    status: OrganizationStatus
    settings: dict[str, Any] | None
    subscription_plan: str | None
    subscription_expires_at: datetime | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrganizationDetailResponse(OrganizationResponse):
    """Detailed organization response with memberships.

    memberships/branches/warehouses are non-optional, defaulted lists
    (not `| None`) because the sole route that returns this
    (get_organization) always populates all three before responding —
    matching the frontend's OrganizationDetail, which types them as
    required arrays, not nullable.
    """

    memberships: list["MembershipResponse"] = Field(default_factory=list)
    branches: list["BranchResponse"] = Field(default_factory=list)
    warehouses: list["WarehouseResponse"] = Field(default_factory=list)


class BranchResponse(BaseModel):
    """Branch response schema."""

    id: UUID
    organization_id: UUID
    name: str
    code: str
    address_line1: str | None
    address_line2: str | None
    city: str | None
    state: str | None
    country: str | None
    postal_code: str | None
    phone_number: str | None
    email: str | None
    is_headquarters: bool
    is_active: bool
    # See BranchCreateRequest.metadata_ note above — renamed to match.
    metadata_: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WarehouseResponse(BaseModel):
    """Warehouse response schema."""

    id: UUID
    organization_id: UUID
    branch_id: UUID | None
    name: str
    code: str
    type: str
    address_line1: str | None
    address_line2: str | None
    city: str | None
    state: str | None
    country: str | None
    postal_code: str | None
    is_active: bool
    is_default: bool
    # See BranchCreateRequest.metadata_ note above — renamed to match.
    metadata_: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MembershipResponse(BaseModel):
    """Organization membership response schema.

    `role` is intentionally optional with no `from_attributes` source:
    OrganizationMembership no longer has a `role` column (role moved to
    Access's RoleAssignment). model_validate(membership) alone will
    leave this as None — routes must explicitly set
    `response.role = ...` after validation, the same way they already
    do for user_email/user_full_name. See
    OrganizationService.get_membership_role_code().
    """

    id: UUID
    user_id: UUID
    organization_id: UUID
    role: str | None = None
    is_active: bool
    invited_by: UUID | None
    invited_at: datetime | None
    accepted_at: datetime | None
    joined_at: datetime | None
    # Confirmed against organization/models.py: OrganizationMembership
    # has this field (mapped to column "metadata", same pattern as
    # Branch/Warehouse). Unlike `role`, this one IS a real attribute on
    # the ORM object, so from_attributes populates it automatically —
    # no route-side population needed.
    metadata_: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime

    user_email: str | None = None
    user_full_name: str | None = None

    model_config = {"from_attributes": True}


class MembershipWithUserResponse(MembershipResponse):
    """Membership response with full user details."""

    user: UserResponse | None = None


class InviteResponse(BaseModel):
    """Invitation response schema."""

    message: str
    invitation_id: UUID | None = None
    user_exists: bool = False
    user_id: UUID | None = None


from app.modules.identity.schemas import UserResponse  # noqa: E402