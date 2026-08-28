"""Integrations module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.modules.integrations.enums import (
    IntegrationType,
    IntegrationStatus,
    WebhookEvent,
    WebhookDeliveryStatus,
)


# ===== Integration Schemas =====

class IntegrationCreateRequest(BaseModel):
    """Integration creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Integration name")
    type: IntegrationType = Field(..., description="Integration type")
    provider: str = Field(..., min_length=1, max_length=100, description="Provider name")
    config: Optional[dict[str, Any]] = Field(None, description="Integration configuration")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        """Validate and normalize provider."""
        return value.strip().lower()


class IntegrationUpdateRequest(BaseModel):
    """Integration update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Integration name")
    status: Optional[IntegrationStatus] = Field(None, description="Integration status")
    is_enabled: Optional[bool] = Field(None, description="Whether the integration is enabled")
    config: Optional[dict[str, Any]] = Field(None, description="Integration configuration")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class IntegrationConfigCreateRequest(BaseModel):
    """Integration config creation request schema."""

    key: str = Field(..., min_length=1, max_length=255, description="Configuration key")
    value: str = Field(..., description="Configuration value")
    is_secret: bool = Field(False, description="Whether the value is a secret")


class IntegrationConfigResponse(BaseModel):
    """Integration config response schema."""

    id: UUID
    integration_id: UUID
    key: str
    value: Optional[str]
    is_secret: bool
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IntegrationResponse(BaseModel):
    """Integration response schema."""

    id: UUID
    organization_id: UUID
    name: str
    type: IntegrationType
    provider: str
    status: IntegrationStatus
    is_enabled: bool
    config: Optional[dict[str, Any]]
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IntegrationDetailResponse(IntegrationResponse):
    """Detailed integration response with relationships."""

    configs: list[IntegrationConfigResponse] = Field(default_factory=list)
    webhooks: list["WebhookResponse"] = Field(default_factory=list)


class IntegrationHealthResponse(BaseModel):
    """Integration health response schema."""

    integration_id: UUID
    name: str
    status: IntegrationStatus
    is_enabled: bool
    last_check: Optional[datetime]
    error: Optional[str]
    metadata: Optional[dict[str, Any]]


# ===== Webhook Schemas =====

class WebhookCreateRequest(BaseModel):
    """Webhook creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Webhook name")
    url: str = Field(..., description="Webhook endpoint URL")
    events: list[str] = Field(..., min_length=1, description="List of events")
    integration_id: Optional[UUID] = Field(None, description="Integration ID")
    secret: Optional[str] = Field(None, min_length=8, max_length=255, description="Webhook secret")
    is_active: bool = Field(True, description="Whether the webhook is active")
    retry_count: int = Field(3, ge=0, le=10, description="Number of retry attempts")
    timeout_seconds: int = Field(30, ge=1, le=60, description="Timeout in seconds")
    headers: Optional[dict[str, str]] = Field(None, description="Custom headers")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        """Validate URL format."""
        if not value.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return value.strip()


class WebhookUpdateRequest(BaseModel):
    """Webhook update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Webhook name")
    url: Optional[str] = Field(None, description="Webhook endpoint URL")
    events: Optional[list[str]] = Field(None, min_length=1, description="List of events")
    secret: Optional[str] = Field(None, min_length=8, max_length=255, description="Webhook secret")
    is_active: Optional[bool] = Field(None, description="Whether the webhook is active")
    retry_count: Optional[int] = Field(None, ge=0, le=10, description="Number of retry attempts")
    timeout_seconds: Optional[int] = Field(None, ge=1, le=60, description="Timeout in seconds")
    headers: Optional[dict[str, str]] = Field(None, description="Custom headers")
    metadata: Optional[dict[str, Any]] = Field(None, description="Additional metadata")


class WebhookResponse(BaseModel):
    """Webhook response schema."""

    id: UUID
    organization_id: UUID
    integration_id: Optional[UUID]
    name: str
    url: str
    events: list[str]
    is_active: bool
    retry_count: int
    timeout_seconds: int
    headers: Optional[dict[str, str]]
    metadata: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WebhookDeliveryResponse(BaseModel):
    """Webhook delivery response schema."""

    id: UUID
    webhook_id: UUID
    event: str
    response_status: Optional[int]
    response_body: Optional[str]
    error: Optional[str]
    attempts: int
    status: WebhookDeliveryStatus
    next_retry_at: Optional[datetime]
    delivered_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class WebhookEventRequest(BaseModel):
    """Webhook event request schema."""

    event: str = Field(..., description="Event type")
    payload: dict[str, Any] = Field(..., description="Event payload")
    delivery_id: Optional[UUID] = Field(None, description="Delivery ID for tracking")


# Forward references
IntegrationDetailResponse.model_rebuild()