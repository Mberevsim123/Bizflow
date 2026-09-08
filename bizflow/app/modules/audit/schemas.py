"""Audit module schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.modules.audit.enums import AuditAction, AuditEntityType

_METADATA_FIELD = Field(
    default=None,
    alias="metadata",
    validation_alias=AliasChoices("metadata", "extra_metadata"),
    serialization_alias="metadata",
    description="Additional audit metadata",
)


def _optional_tz_aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is not None and value.tzinfo is None:
        raise ValueError("Datetime must include timezone information")
    return value


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


class AuditChangeResponse(BaseModel):
    """Audit change response schema."""

    id: UUID
    audit_log_id: UUID
    field_name: str
    old_value: Optional[str]
    new_value: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditChangeCreateRequest(BaseModel):
    """Audit change request schema for field-level diffs."""

    field_name: str = Field(..., min_length=1, max_length=255)
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None

    @field_validator("field_name")
    @classmethod
    def normalize_field_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("field_name cannot be blank")
        return value


class AuditLogResponse(BaseModel):
    """Audit log response schema."""

    id: UUID
    organization_id: Optional[UUID]
    user_id: Optional[UUID]
    action: AuditAction
    entity_type: AuditEntityType
    entity_id: Optional[UUID]
    changes: Optional[list[dict[str, Any]]]
    ip_address: Optional[str]
    user_agent: Optional[str]
    timestamp: datetime
    extra_metadata: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime

    # Nested fields
    user_name: Optional[str] = None
    user_email: Optional[str] = None

    model_config = {"from_attributes": True, "populate_by_name": True}


class AuditLogDetailResponse(AuditLogResponse):
    """Detailed audit log response with changes."""

    change_records: list[AuditChangeResponse] = Field(default_factory=list)


class AuditLogCreateRequest(BaseModel):
    """Audit log creation contract for internal module integrations."""

    action: AuditAction
    entity_type: AuditEntityType
    organization_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    entity_id: Optional[UUID] = None
    changes: Optional[list[AuditChangeCreateRequest]] = None
    ip_address: Optional[str] = Field(None, max_length=45)
    user_agent: Optional[str] = Field(None, max_length=1000)
    timestamp: Optional[datetime] = None
    extra_metadata: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("ip_address", "user_agent")
    @classmethod
    def normalize_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _optional_tz_aware(value)

    @model_validator(mode="after")
    def validate_entity_reference(self) -> "AuditLogCreateRequest":
        if self.entity_id is None and self.entity_type not in {
            AuditEntityType.SYSTEM,
            AuditEntityType.SECURITY_EVENT,
            AuditEntityType.AUDIT_LOG,
            AuditEntityType.OTHER,
        }:
            raise ValueError("entity_id is required for business entity audit logs")
        return self


class AuditFilterRequest(BaseModel):
    """Audit filter request schema."""

    action: Optional[AuditAction] = None
    entity_type: Optional[AuditEntityType] = None
    entity_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    organization_id: Optional[UUID] = None

    @field_validator("start_date", "end_date")
    @classmethod
    def validate_datetimes(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _optional_tz_aware(value)

    @model_validator(mode="after")
    def validate_date_range(self) -> "AuditFilterRequest":
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self
