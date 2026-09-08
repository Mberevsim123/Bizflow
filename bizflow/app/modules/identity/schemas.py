"""Identity module Pydantic schemas for request/response validation.

Supports email, phone, and professional authentication flows with E.164 validation,
strict password policies, and typed Enum serializations.
"""
from datetime import datetime
import re
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.common.enums import AccountStatus, LoginMethod, PhoneVerificationStatus
from app.modules.identity.models import validate_password_strength

# Shared E.164 Regex Pattern (+ followed by 7-15 digits, no leading zero after country code)
E164_REGEX = r"^\+[1-9]\d{6,14}$"


def validate_e164_phone(value: str | None) -> str | None:
    """Validate and canonicalize phone number to strict E.164 format."""
    if not value or not isinstance(value, str):
        return None

    cleaned_str = value.strip()
    if not cleaned_str:
        return None

    # Remove formatting characters like spaces, dashes, or parentheses
    cleaned = re.sub(r"[\s\-\(\)]", "", cleaned_str)

    # Ensure leading '+'
    if not cleaned.startswith("+"):
        cleaned = "+" + cleaned

    if not re.match(E164_REGEX, cleaned):
        raise ValueError("Phone number must be in valid E.164 format (e.g., +1234567890)")

    return cleaned


def strip_required(value: str) -> str:
    """Trim required string fields and reject blank values."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value cannot be blank")
    return cleaned


def strip_optional(value: str | None) -> str | None:
    """Trim optional string fields and normalize blanks to None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


# ===== Request Schemas =====


class UserRegisterRequest(BaseModel):
    """User registration request schema with email or phone."""

    email: EmailStr | None = Field(None, description="User email address")
    phone_number: str | None = Field(None, description="User phone number in E.164 format")
    password: str = Field(..., min_length=8, description="User password (min 8 chars)")
    full_name: str | None = Field(None, max_length=255, description="User's full name")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        """Normalize email to lowercase if provided."""
        if value and isinstance(value, str):
            cleaned = value.strip().lower()
            return cleaned if cleaned else None
        return None

    @field_validator("phone_number", mode="before")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        """Validate and normalize phone number to E.164."""
        return validate_e164_phone(value)

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        """Enforce password strength policy."""
        return validate_password_strength(value)

    @field_validator("full_name", mode="before")
    @classmethod
    def normalize_full_name(cls, value: str | None) -> str | None:
        return strip_optional(value)

    @model_validator(mode="after")
    def validate_at_least_one_identifier(self) -> "UserRegisterRequest":
        """Validate that at least one identifier (email or phone) is provided."""
        if not self.email and not self.phone_number:
            raise ValueError("Either email or phone_number must be provided")
        return self


class UserLoginRequest(BaseModel):
    """User login request schema supporting email or phone."""

    identifier: str = Field(..., description="Email address or phone number in E.164 format")
    password: str = Field(..., description="User password")

    @field_validator("identifier", mode="before")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        """Normalize identifier (email to lowercase, phone to E.164)."""
        if not value or not isinstance(value, str):
            raise ValueError("Identifier is required")

        cleaned_val = value.strip()

        if "@" in cleaned_val:
            return cleaned_val.lower()

        # Phone validation fallback
        normalized_phone = validate_e164_phone(cleaned_val)
        if not normalized_phone:
            raise ValueError("Invalid phone number format")

        return normalized_phone


class TokenRefreshRequest(BaseModel):
    """Token refresh request schema."""

    refresh_token: str = Field(..., description="JWT refresh token")

    _normalize_refresh_token = field_validator("refresh_token", mode="before")(strip_required)


class PasswordChangeRequest(BaseModel):
    """Password change request schema."""

    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)


class PasswordResetRequest(BaseModel):
    """Password reset request schema."""

    identifier: str = Field(..., description="Email address or phone number")

    @field_validator("identifier", mode="before")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        if not value or not isinstance(value, str):
            raise ValueError("Identifier is required")

        cleaned_val = value.strip()
        if "@" in cleaned_val:
            return cleaned_val.lower()

        normalized_phone = validate_e164_phone(cleaned_val)
        if not normalized_phone:
            raise ValueError("Invalid phone number format")
        return normalized_phone


class PasswordResetConfirmRequest(BaseModel):
    """Password reset confirmation schema."""

    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, description="New password")

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)


class EmailVerificationRequest(BaseModel):
    """Email verification request schema."""

    token: str = Field(..., description="Email verification token")

    _normalize_token = field_validator("token", mode="before")(strip_required)


class PhoneVerificationRequest(BaseModel):
    """Phone verification request schema."""

    phone_number: str = Field(..., description="Phone number to verify in E.164 format")

    @field_validator("phone_number", mode="before")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = validate_e164_phone(value)
        if not phone:
            raise ValueError("Phone number is required")
        return phone


class PhoneVerificationConfirmRequest(BaseModel):
    """Phone verification confirmation schema."""

    phone_number: str = Field(..., description="Phone number to verify in E.164 format")
    code: str = Field(..., min_length=4, max_length=8, description="Verification code")

    @field_validator("phone_number", mode="before")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = validate_e164_phone(value)
        if not phone:
            raise ValueError("Phone number is required")
        return phone

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        code = strip_required(value)
        if not code.isdigit():
            raise ValueError("Verification code must contain only digits")
        return code


class SendVerificationCodeRequest(BaseModel):
    """Request to send a verification code."""

    phone_number: str = Field(..., description="Phone number to send code to in E.164 format")

    @field_validator("phone_number", mode="before")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = validate_e164_phone(value)
        if not phone:
            raise ValueError("Phone number is required")
        return phone


# ===== Response Schemas =====


class UserResponse(BaseModel):
    """User response schema (public-facing)."""

    id: UUID
    email: str | None = None
    phone_number: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    status: AccountStatus
    is_superuser: bool
    email_verified_at: datetime | None = None
    phone_verified_at: datetime | None = None
    phone_verification_status: PhoneVerificationStatus
    last_login_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Authentication token response schema."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="Bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiration in seconds")
    login_method: LoginMethod | None = Field(None, description="Typed login method used")
    user: UserResponse | None = Field(None, description="Authenticated user object")

    model_config = {"from_attributes": True}


class TokenRefreshResponse(BaseModel):
    """Token refresh response schema."""

    access_token: str = Field(..., description="New JWT access token")
    refresh_token: str | None = Field(None, description="New rotated JWT refresh token")
    token_type: str = Field(default="Bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiration in seconds")

    model_config = {"from_attributes": True}


class AuthStatusResponse(BaseModel):
    """Authentication status response schema."""

    authenticated: bool
    user: UserResponse | None = None
    login_method: LoginMethod | None = None

    model_config = {"from_attributes": True}


class PasswordResetResponse(BaseModel):
    """Password reset response schema."""

    message: str = "Password reset sent"
    reset_token: str | None = None
    method: str | None = None


class PhoneVerificationResponse(BaseModel):
    """Phone verification response schema."""

    message: str = "Verification code sent"
    phone_number: str
    expires_in_seconds: int = 600


class VerificationCodeResponse(BaseModel):
    """Verification code response schema."""

    message: str = "Verification code sent"
    phone_number: str
    expires_in_seconds: int = 600
    code: str | None = None  # Included in development mode only
