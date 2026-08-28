"""Audit module schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.audit.enums import AuditAction, AuditEntityType


class AuditChangeResponse(BaseModel):
    """Audit change response schema."""

    id: UUID
    audit_log_id: UUID
    field_name: str
    old_value: Optional[str]
    new_value: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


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
    metadata: Optional[dict[str, Any]]
    created_at: datetime

    # Nested fields
    user_name: Optional[str] = None
    user_email: Optional[str] = None

    model_config = {"from_attributes": True}


class AuditLogDetailResponse(AuditLogResponse):
    """Detailed audit log response with changes."""

    change_records: list[AuditChangeResponse] = Field(default_factory=list)


class AuditFilterRequest(BaseModel):
    """Audit filter request schema."""

    action: Optional[AuditAction] = None
    entity_type: Optional[AuditEntityType] = None
    entity_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    organization_id: Optional[UUID] = None