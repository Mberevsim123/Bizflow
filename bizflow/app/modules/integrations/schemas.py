"""Integrations module Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from app.modules.integrations.enums import (
    IntegrationType,
    IntegrationStatus,
    WebhookEvent,
    WebhookDeliveryStatus,
    SUPPORTED_PROVIDERS,
)

_METADATA_FIELD = Field(
    default=None,
    alias="metadata",
    validation_alias=AliasChoices("metadata", "metadata_"),
    serialization_alias="metadata",
    description="Additional metadata",
)


def _strip_required(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Value cannot be blank")
    return value


def _strip_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _normalize_provider(value: str) -> str:
    return _strip_required(value).lower().replace("-", "_").replace(" ", "_")


def _normalize_events(values: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    supported = {event.value for event in WebhookEvent}
    for value in values:
        event = _strip_required(value).lower()
        if event not in supported:
            raise ValueError(f"Unsupported webhook event '{event}'")
        if event not in seen:
            seen.add(event)
            normalized.append(event)
    return normalized


def _normalize_headers(headers: Optional[dict[str, str]]) -> Optional[dict[str, str]]:
    if headers is None:
        return None
    normalized: dict[str, str] = {}
    blocked = {"host", "content-length", "authorization", "x-webhook-signature"}
    for key, value in headers.items():
        clean_key = _strip_required(key).lower()
        if clean_key in blocked:
            raise ValueError(f"Header '{clean_key}' is managed by BizFlow")
        normalized[clean_key] = str(value).strip()
    return normalized


# ===== Integration Schemas =====

class IntegrationCreateRequest(BaseModel):
    """Integration creation request schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Integration name")
    type: IntegrationType = Field(..., description="Integration type")
    provider: str = Field(..., min_length=1, max_length=100, description="Provider name")
    config: Optional[dict[str, Any]] = Field(None, description="Integration configuration")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        """Validate and normalize provider."""
        return _normalize_provider(value)

    @model_validator(mode="after")
    def validate_provider_supported_for_type(self) -> "IntegrationCreateRequest":
        supported = SUPPORTED_PROVIDERS.get(self.type, set())
        if supported and self.provider not in supported:
            raise ValueError(
                f"Provider '{self.provider}' is not supported for integration type '{self.type.value}'"
            )
        return self


class IntegrationUpdateRequest(BaseModel):
    """Integration update request schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Integration name")
    status: Optional[IntegrationStatus] = Field(None, description="Integration status")
    is_enabled: Optional[bool] = Field(None, description="Whether the integration is enabled")
    config: Optional[dict[str, Any]] = Field(None, description="Integration configuration")
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


class IntegrationConfigCreateRequest(BaseModel):
    """Integration config creation request schema."""

    key: str = Field(..., min_length=1, max_length=255, description="Configuration key")
    value: str = Field(..., description="Configuration value")
    is_secret: bool = Field(False, description="Whether the value is a secret")

    @field_validator("key")
    @classmethod
    def normalize_key(cls, value: str) -> str:
        return _strip_required(value).lower().replace(" ", "_")

    @field_validator("value")
    @classmethod
    def validate_value(cls, value: str) -> str:
        return _strip_required(value)


class IntegrationConfigResponse(BaseModel):
    """Integration config response schema."""

    id: UUID
    integration_id: UUID
    key: str
    value: Optional[str]
    is_secret: bool
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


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
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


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
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD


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
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        """Validate URL format."""
        value = value.strip()
        if not value.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        if value.startswith("http://") and "localhost" not in value and "127.0.0.1" not in value:
            raise ValueError("Production webhook URLs must use https://")
        return value

    @field_validator("events")
    @classmethod
    def validate_events(cls, value: list[str]) -> list[str]:
        return _normalize_events(value)

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: Optional[dict[str, str]]) -> Optional[dict[str, str]]:
        return _normalize_headers(value)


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
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return WebhookCreateRequest.validate_url(value)

    @field_validator("events")
    @classmethod
    def validate_events(cls, value: Optional[list[str]]) -> Optional[list[str]]:
        if value is None:
            return None
        return _normalize_events(value)

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: Optional[dict[str, str]]) -> Optional[dict[str, str]]:
        return _normalize_headers(value)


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
    metadata_: Optional[dict[str, Any]] = _METADATA_FIELD
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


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
    idempotency_key: Optional[str]
    next_retry_at: Optional[datetime]
    delivered_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class WebhookEventRequest(BaseModel):
    """Webhook event request schema."""

    event: str = Field(..., description="Event type")
    payload: dict[str, Any] = Field(..., description="Event payload")
    delivery_id: Optional[UUID] = Field(None, description="Delivery ID for tracking")
    idempotency_key: Optional[str] = Field(None, min_length=8, max_length=255, description="Retry-safe delivery key")

    @field_validator("event")
    @classmethod
    def validate_event(cls, value: str) -> str:
        return _normalize_events([value])[0]

    @field_validator("idempotency_key")
    @classmethod
    def normalize_idempotency_key(cls, value: Optional[str]) -> Optional[str]:
        return _strip_optional(value)


# Forward references
IntegrationDetailResponse.model_rebuild()
