"""Integrations module SQLAlchemy ORM models.

Defines the database schema for third-party integrations and webhooks.
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Enum as SQLEnum,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.types import PrimaryKey
from app.common.utils import utc_now
from app.core.database import Base
from app.modules.integrations.enums import (
    IntegrationType,
    IntegrationStatus,
    WebhookDeliveryStatus,
)

if TYPE_CHECKING:
    from app.modules.organization.models import Organization


class Integration(Base): 
    __tablename__ = "integrations"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique integration identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Associated organization ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Integration display name",
    )
    type: Mapped[IntegrationType] = mapped_column(
        SQLEnum(IntegrationType),
        nullable=False,
        doc="Integration type",
    )
    provider: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Provider name",
    )
    status: Mapped[IntegrationStatus] = mapped_column(
        SQLEnum(IntegrationStatus),
        default=IntegrationStatus.PENDING,
        nullable=False,
        doc="Integration status",
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the integration is enabled",
    )
    config: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Integration configuration",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    configs: Mapped[list["IntegrationConfig"]] = relationship(
        back_populates="integration",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    webhooks: Mapped[list["Webhook"]] = relationship(
        back_populates="integration",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_integrations_name_not_blank"),
        CheckConstraint("length(trim(provider)) > 0", name="ck_integrations_provider_not_blank"),
        Index("ix_integrations_organization_id", "organization_id"),
        Index("ix_integrations_type", "type"),
        Index("ix_integrations_status", "status"),
        Index("ix_integrations_provider", "provider"),
        Index("ix_integrations_org_type_provider", "organization_id", "type", "provider"),
        Index("ix_integrations_is_enabled", "is_enabled"),
        Index("ix_integrations_created_at", "created_at"),
        UniqueConstraint("organization_id", "type", "provider", name="uq_integrations_org_type_provider"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        type: IntegrationType,
        provider: str,
        **kwargs: Any,
    ) -> "Integration":
        """Create a new integration instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            type=type,
            provider=provider.strip().lower(),
            **kwargs,
        )

    def enable(self) -> None:
        """Enable the integration."""
        self.is_enabled = True
        self.status = IntegrationStatus.ACTIVE

    def disable(self) -> None:
        """Disable the integration."""
        self.is_enabled = False
        self.status = IntegrationStatus.INACTIVE

    def set_error(self, error: str) -> None:
        """Set the integration to error state."""
        self.status = IntegrationStatus.ERROR
        if self.metadata_ is None:
            self.metadata_ = {}
        self.metadata_["last_error"] = error
        self.metadata_["last_error_at"] = utc_now().isoformat()

    def __repr__(self) -> str:
        return f"<Integration(id={self.id}, name={self.name}, type={self.type})>"


class IntegrationConfig(Base):
    __tablename__ = "integration_configs"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique config identifier",
    )
    integration_id: Mapped[UUID] = mapped_column(
        ForeignKey("integrations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Integration ID",
    )
    key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Configuration key",
    )
    value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Configuration value",
    )
    is_secret: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Whether the value is a secret",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    integration: Mapped["Integration"] = relationship(
        back_populates="configs",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(key)) > 0", name="ck_integration_configs_key_not_blank"),
        CheckConstraint("length(value) > 0", name="ck_integration_configs_value_not_blank"),
        Index("ix_integration_configs_integration_id", "integration_id"),
        Index("ix_integration_configs_key", "key"),
        UniqueConstraint(
            "integration_id",
            "key",
            name="uq_integration_configs_integration_key",
        ),
    )

    @classmethod
    def create(
        cls,
        integration_id: UUID,
        key: str,
        value: str,
        is_secret: bool = False,
        **kwargs: Any,
    ) -> "IntegrationConfig":
        """Create a new integration config instance."""
        return cls(
            integration_id=integration_id,
            key=key.strip(),
            value=value,
            is_secret=is_secret,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<IntegrationConfig(key={self.key}, integration={self.integration_id})>"


class Webhook(Base):
    __tablename__ = "webhooks"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique webhook identifier",
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        doc="Organization ID",
    )
    integration_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("integrations.id", ondelete="SET NULL"),
        nullable=True,
        doc="Integration ID",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Webhook display name",
    )
    url: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        doc="Webhook endpoint URL",
    )
    events: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        doc="List of events to trigger this webhook",
    )
    secret: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Webhook secret for signature verification",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the webhook is active",
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=3,
        nullable=False,
        doc="Number of retry attempts",
    )
    timeout_seconds: Mapped[int] = mapped_column(
        Integer,
        default=30,
        nullable=False,
        doc="Timeout in seconds",
    )
    headers: Mapped[Optional[dict[str, str]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Custom headers to include",
    )
    metadata_: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        doc="Additional metadata",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
        doc="Last update timestamp",
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        lazy="selectin",
        viewonly=True,
    )
    integration: Mapped[Optional["Integration"]] = relationship(
        back_populates="webhooks",
        lazy="selectin",
    )
    deliveries: Mapped[list["WebhookDelivery"]] = relationship(
        back_populates="webhook",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_webhooks_name_not_blank"),
        CheckConstraint("length(trim(url)) > 0", name="ck_webhooks_url_not_blank"),
        CheckConstraint("retry_count >= 0 AND retry_count <= 10", name="ck_webhooks_retry_count_range"),
        CheckConstraint("timeout_seconds >= 1 AND timeout_seconds <= 60", name="ck_webhooks_timeout_seconds_range"),
        Index("ix_webhooks_organization_id", "organization_id"),
        Index("ix_webhooks_integration_id", "integration_id"),
        Index("ix_webhooks_is_active", "is_active"),
        Index("ix_webhooks_created_at", "created_at"),
    )

    @classmethod
    def create(
        cls,
        organization_id: UUID,
        name: str,
        url: str,
        events: list[str],
        **kwargs: Any,
    ) -> "Webhook":
        """Create a new webhook instance."""
        return cls(
            organization_id=organization_id,
            name=name.strip(),
            url=url.strip(),
            events=events,
            **kwargs,
        )

    def enable(self) -> None:
        """Enable the webhook."""
        self.is_active = True

    def disable(self) -> None:
        """Disable the webhook."""
        self.is_active = False

    def __repr__(self) -> str:
        return f"<Webhook(id={self.id}, name={self.name}, url={self.url})>"


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"

    id: Mapped[PrimaryKey] = mapped_column(
        primary_key=True,
        default=uuid4,
        doc="Unique delivery identifier",
    )
    webhook_id: Mapped[UUID] = mapped_column(
        ForeignKey("webhooks.id", ondelete="CASCADE"),
        nullable=False,
        doc="Webhook ID",
    )
    event: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Event type",
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        doc="Request payload",
    )
    response_status: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="HTTP response status",
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Idempotency key for fair retry-safe delivery creation",
    )
    response_body: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="HTTP response body",
    )
    error: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Error message if any",
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        doc="Number of attempts",
    )
    status: Mapped[WebhookDeliveryStatus] = mapped_column(
        SQLEnum(WebhookDeliveryStatus),
        default=WebhookDeliveryStatus.PENDING,
        nullable=False,
        doc="Delivery status",
    )
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Next retry timestamp",
    )
    delivered_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Delivery timestamp",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        doc="Creation timestamp",
    )

    # Relationships
    webhook: Mapped["Webhook"] = relationship(
        back_populates="deliveries",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("length(trim(event)) > 0", name="ck_webhook_deliveries_event_not_blank"),
        CheckConstraint(
            "response_status IS NULL OR (response_status >= 100 AND response_status <= 599)",
            name="ck_webhook_deliveries_response_status_range",
        ),
        CheckConstraint("attempts >= 0", name="ck_webhook_deliveries_attempts_non_negative"),
        CheckConstraint(
            "delivered_at IS NULL OR status = 'DELIVERED'",
            name="ck_webhook_deliveries_delivered_status",
        ),
        Index("ix_webhook_deliveries_webhook_id", "webhook_id"),
        Index("ix_webhook_deliveries_event", "event"),
        Index("ix_webhook_deliveries_status", "status"),
        Index("ix_webhook_deliveries_created_at", "created_at"),
        Index("ix_webhook_deliveries_next_retry_at", "next_retry_at"),
        UniqueConstraint("webhook_id", "idempotency_key", name="uq_webhook_deliveries_webhook_idempotency_key"),
    )

    @classmethod
    def create(
        cls,
        webhook_id: UUID,
        event: str,
        payload: dict[str, Any],
        **kwargs: Any,
    ) -> "WebhookDelivery":
        """Create a new webhook delivery instance."""
        return cls(
            webhook_id=webhook_id,
            event=event.strip(),
            payload=payload,
            **kwargs,
        )

    def mark_delivered(self, status_code: int, response_body: Optional[str] = None) -> None:
        """Mark the delivery as successful."""
        self.status = WebhookDeliveryStatus.DELIVERED
        self.response_status = status_code
        self.response_body = response_body
        self.delivered_at = utc_now()

    def mark_failed(self, error: str, retry_at: Optional[datetime] = None) -> None:
        """Mark the delivery as failed."""
        self.attempts += 1
        self.status = WebhookDeliveryStatus.FAILED
        self.error = error
        if retry_at:
            self.next_retry_at = retry_at
            self.status = WebhookDeliveryStatus.RETRYING

    def __repr__(self) -> str:
        return f"<WebhookDelivery(id={self.id}, event={self.event}, status={self.status})>"
