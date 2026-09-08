"""Integrations module repository layer.

Provides data access operations for integrations, webhooks, and deliveries.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.utils import utc_now
from app.core.exceptions import ResourceNotFoundError
from app.core.logging import get_logger
from app.modules.integrations.models import (
    Integration,
    IntegrationConfig,
    Webhook,
    WebhookDelivery,
)
from app.modules.integrations.enums import (
    IntegrationType,
    IntegrationStatus,
    WebhookDeliveryStatus,
)

logger = get_logger(__name__)


class IntegrationRepository:
    """Repository for Integration database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Integration:
        """Create a new integration."""
        integration = Integration.create(**kwargs)
        self._session.add(integration)
        await self._session.flush()
        logger.info("integration_created", integration_id=str(integration.id))
        return integration

    async def get_by_id(
        self,
        integration_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Integration]:
        """Get an integration by ID."""
        stmt = select(Integration).where(Integration.id == integration_id)
        if organization_id:
            stmt = stmt.where(Integration.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Integration.configs),
            selectinload(Integration.webhooks),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        integration_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Integration:
        """Get an integration by ID or raise ResourceNotFoundError."""
        integration = await self.get_by_id(integration_id, organization_id)
        if integration is None:
            raise ResourceNotFoundError("Integration", str(integration_id))
        return integration

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        integration_type: Optional[IntegrationType] = None,
        status: Optional[IntegrationStatus] = None,
        is_enabled: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[list[Integration], int]:
        """Get integrations for an organization with filters."""
        conditions = [Integration.organization_id == organization_id]

        if integration_type:
            conditions.append(Integration.type == integration_type)
        if status:
            conditions.append(Integration.status == status)
        if is_enabled is not None:
            conditions.append(Integration.is_enabled == is_enabled)
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Integration.name.ilike(search_term),
                    Integration.provider.ilike(search_term),
                )
            )

        count_stmt = select(func.count()).select_from(Integration).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Integration)
            .where(and_(*conditions))
            .options(
                selectinload(Integration.configs),
                selectinload(Integration.webhooks),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Integration.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_type(
        self,
        organization_id: UUID,
        integration_type: IntegrationType,
        provider: Optional[str] = None,
        only_enabled: bool = True,
    ) -> Optional[Integration]:
        """Get integration by type."""
        conditions = [
            Integration.organization_id == organization_id,
            Integration.type == integration_type,
        ]
        if only_enabled:
            conditions.append(Integration.is_enabled.is_(True))
        if provider:
            conditions.append(Integration.provider == provider)
        stmt = select(Integration).where(and_(*conditions))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active(self, organization_id: UUID) -> list[Integration]:
        """Get all active integrations."""
        stmt = select(Integration).where(
            Integration.organization_id == organization_id,
            Integration.is_enabled.is_(True),
            Integration.status == IntegrationStatus.ACTIVE,
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, integration: Integration, **kwargs: Any) -> Integration:
        """Update an integration."""
        for key, value in kwargs.items():
            if hasattr(integration, key):
                setattr(integration, key, value)
        await self._session.flush()
        logger.info("integration_updated", integration_id=str(integration.id))
        return integration

    async def delete(self, integration: Integration) -> None:
        """Delete an integration."""
        await self._session.delete(integration)
        await self._session.flush()
        logger.info("integration_deleted", integration_id=str(integration.id))


class IntegrationConfigRepository:
    """Repository for IntegrationConfig database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> IntegrationConfig:
        """Create a new integration config."""
        config = IntegrationConfig.create(**kwargs)
        self._session.add(config)
        await self._session.flush()
        return config

    async def get_by_id(
        self,
        config_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[IntegrationConfig]:
        """Get a config by ID."""
        stmt = (
            select(IntegrationConfig)
            .join(Integration, Integration.id == IntegrationConfig.integration_id)
            .where(IntegrationConfig.id == config_id)
            .options(selectinload(IntegrationConfig.integration))
        )
        if organization_id:
            stmt = stmt.where(Integration.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_integration(
        self,
        integration_id: UUID,
        organization_id: Optional[UUID] = None,
        key: Optional[str] = None,
    ) -> list[IntegrationConfig]:
        """Get configs for an integration."""
        conditions = [IntegrationConfig.integration_id == integration_id]
        if key:
            conditions.append(IntegrationConfig.key == key)

        stmt = select(IntegrationConfig)
        if organization_id:
            stmt = stmt.join(Integration, Integration.id == IntegrationConfig.integration_id)
            conditions.append(Integration.organization_id == organization_id)
        stmt = stmt.where(and_(*conditions))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_value(
        self,
        integration_id: UUID,
        key: str,
        organization_id: Optional[UUID] = None,
    ) -> Optional[str]:
        """Get a config value by key."""
        stmt = (
            select(IntegrationConfig)
            .join(Integration, Integration.id == IntegrationConfig.integration_id)
            .where(
                IntegrationConfig.integration_id == integration_id,
                IntegrationConfig.key == key,
            )
        )
        if organization_id:
            stmt = stmt.where(Integration.organization_id == organization_id)
        result = await self._session.execute(stmt)
        config = result.scalar_one_or_none()
        return config.value if config else None

    async def set_value(
        self,
        integration_id: UUID,
        key: str,
        value: str,
        is_secret: bool = False,
        organization_id: Optional[UUID] = None,
    ) -> IntegrationConfig:
        """Set a config value."""
        existing = await self.get_by_integration(integration_id, organization_id, key)
        if existing:
            config = existing[0]
            config.value = value
            config.is_secret = is_secret
            await self._session.flush()
            return config

        return await self.create(
            integration_id=integration_id,
            key=key,
            value=value,
            is_secret=is_secret,
        )

    async def delete(self, config: IntegrationConfig) -> None:
        """Delete a config."""
        await self._session.delete(config)
        await self._session.flush()


class WebhookRepository:
    """Repository for Webhook database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> Webhook:
        """Create a new webhook."""
        webhook = Webhook.create(**kwargs)
        self._session.add(webhook)
        await self._session.flush()
        logger.info("webhook_created", webhook_id=str(webhook.id))
        return webhook

    async def get_by_id(
        self,
        webhook_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[Webhook]:
        """Get a webhook by ID."""
        stmt = select(Webhook).where(Webhook.id == webhook_id)
        if organization_id:
            stmt = stmt.where(Webhook.organization_id == organization_id)
        stmt = stmt.options(
            selectinload(Webhook.integration),
            selectinload(Webhook.deliveries),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(
        self,
        webhook_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Webhook:
        """Get a webhook by ID or raise ResourceNotFoundError."""
        webhook = await self.get_by_id(webhook_id, organization_id)
        if webhook is None:
            raise ResourceNotFoundError("Webhook", str(webhook_id))
        return webhook

    async def get_by_organization(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        is_active: Optional[bool] = None,
        integration_id: Optional[UUID] = None,
    ) -> Tuple[list[Webhook], int]:
        """Get webhooks for an organization with filters."""
        conditions = [Webhook.organization_id == organization_id]

        if is_active is not None:
            conditions.append(Webhook.is_active == is_active)
        if integration_id:
            conditions.append(Webhook.integration_id == integration_id)

        count_stmt = select(func.count()).select_from(Webhook).where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            select(Webhook)
            .where(and_(*conditions))
            .options(
                selectinload(Webhook.integration),
                selectinload(Webhook.deliveries),
            )
            .offset(offset)
            .limit(limit)
            .order_by(Webhook.name)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_event(
        self,
        organization_id: UUID,
        event: str,
    ) -> list[Webhook]:
        """Get webhooks for a specific event."""
        stmt = (
            select(Webhook)
            .where(
                Webhook.organization_id == organization_id,
                Webhook.is_active.is_(True),
            )
            .options(selectinload(Webhook.integration))
        )
        result = await self._session.execute(stmt)
        return [webhook for webhook in result.scalars().all() if event in webhook.events]

    async def update(self, webhook: Webhook, **kwargs: Any) -> Webhook:
        """Update a webhook."""
        for key, value in kwargs.items():
            if hasattr(webhook, key):
                setattr(webhook, key, value)
        await self._session.flush()
        logger.info("webhook_updated", webhook_id=str(webhook.id))
        return webhook

    async def delete(self, webhook: Webhook) -> None:
        """Delete a webhook."""
        await self._session.delete(webhook)
        await self._session.flush()
        logger.info("webhook_deleted", webhook_id=str(webhook.id))


class WebhookDeliveryRepository:
    """Repository for WebhookDelivery database operations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session."""
        self._session = session

    async def create(self, **kwargs: Any) -> WebhookDelivery:
        """Create a new webhook delivery."""
        delivery = WebhookDelivery.create(**kwargs)
        self._session.add(delivery)
        await self._session.flush()
        return delivery

    async def get_by_id(
        self,
        delivery_id: UUID,
        organization_id: Optional[UUID] = None,
    ) -> Optional[WebhookDelivery]:
        """Get a delivery by ID."""
        stmt = (
            select(WebhookDelivery)
            .join(Webhook, Webhook.id == WebhookDelivery.webhook_id)
            .where(WebhookDelivery.id == delivery_id)
            .options(selectinload(WebhookDelivery.webhook))
        )
        if organization_id:
            stmt = stmt.where(Webhook.organization_id == organization_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_idempotency_key(
        self,
        webhook_id: UUID,
        idempotency_key: str,
    ) -> Optional[WebhookDelivery]:
        """Get an existing delivery by webhook-scoped idempotency key."""
        stmt = select(WebhookDelivery).where(
            WebhookDelivery.webhook_id == webhook_id,
            WebhookDelivery.idempotency_key == idempotency_key,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_webhook(
        self,
        webhook_id: UUID,
        organization_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[list[WebhookDelivery], int]:
        """Get deliveries for a webhook."""
        conditions = [WebhookDelivery.webhook_id == webhook_id]
        base = select(WebhookDelivery)
        count_stmt = select(func.count()).select_from(WebhookDelivery)
        if organization_id:
            base = base.join(Webhook, Webhook.id == WebhookDelivery.webhook_id)
            count_stmt = count_stmt.join(Webhook, Webhook.id == WebhookDelivery.webhook_id)
            conditions.append(Webhook.organization_id == organization_id)

        count_stmt = count_stmt.where(and_(*conditions))
        total = await self._session.scalar(count_stmt) or 0

        stmt = (
            base
            .where(and_(*conditions))
            .options(selectinload(WebhookDelivery.webhook))
            .offset(offset)
            .limit(limit)
            .order_by(WebhookDelivery.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_pending_retries(self, limit: int = 100) -> list[WebhookDelivery]:
        """Get pending retry deliveries."""
        now = utc_now()
        stmt = select(WebhookDelivery).where(
            WebhookDelivery.status == WebhookDeliveryStatus.RETRYING,
            WebhookDelivery.next_retry_at <= now,
        ).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, delivery: WebhookDelivery, **kwargs: Any) -> WebhookDelivery:
        """Update a delivery."""
        for key, value in kwargs.items():
            if hasattr(delivery, key):
                setattr(delivery, key, value)
        await self._session.flush()
        return delivery

    async def cleanup_old_deliveries(self, days: int = 30) -> int:
        """Delete old delivery records."""
        cutoff = utc_now() - timedelta(days=days)
        stmt = select(WebhookDelivery).where(
            WebhookDelivery.created_at < cutoff,
            WebhookDelivery.status.in_([
                WebhookDeliveryStatus.DELIVERED,
                WebhookDeliveryStatus.FAILED,
                WebhookDeliveryStatus.EXPIRED,
            ]),
        )
        result = await self._session.execute(stmt)
        deliveries = result.scalars().all()

        count = 0
        for delivery in deliveries:
            await self._session.delete(delivery)
            count += 1

        await self._session.flush()
        return count
