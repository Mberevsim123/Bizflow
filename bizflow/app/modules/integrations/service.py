"""Integrations module business logic layer.

Implements integration management, configuration, and webhook delivery.
"""
from __future__ import annotations

import hmac
import json
from datetime import timedelta
from typing import Any, Optional, Tuple
from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    ValidationError,
)
from app.common.utils import utc_now
from app.core.logging import get_logger
from app.modules.integrations.enums import (
    IntegrationStatus,
    IntegrationType,
    WebhookDeliveryStatus,
)
from app.modules.integrations.models import (
    Integration,
    IntegrationConfig,
    Webhook,
    WebhookDelivery,
)
from app.modules.integrations.repository import (
    IntegrationConfigRepository,
    IntegrationRepository,
    WebhookDeliveryRepository,
    WebhookRepository,
)

logger = get_logger(__name__)

MAX_INTEGRATION_QUERY_LIMIT = 1000


class IntegrationService:
    """Integration service handling domain logic, configurations, and webhook execution."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize integration service."""
        self._session = session
        self._integration_repo = IntegrationRepository(session)
        self._config_repo = IntegrationConfigRepository(session)
        self._webhook_repo = WebhookRepository(session)
        self._delivery_repo = WebhookDeliveryRepository(session)

    # ===== Integration Operations =====

    async def create_integration(
        self,
        organization_id: UUID,
        name: str,
        type: IntegrationType,
        provider: str,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Integration:
        """Create a new integration."""
        # Domain invariant: a tenant may connect multiple providers in the
        # same category, but not the same provider twice.
        existing = await self._integration_repo.get_by_type(
            organization_id,
            type,
            provider=provider,
            only_enabled=False,
        )
        if existing:
            raise ConflictError(f"Integration provider '{provider}' is already configured")

        integration = await self._integration_repo.create(
            organization_id=organization_id,
            name=name,
            type=type,
            provider=provider,
            status=IntegrationStatus.CONFIGURED,
            **kwargs,
        )

        logger.info(
            "integration_created",
            integration_id=str(integration.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return integration

    async def get_integration(self, integration_id: UUID, organization_id: UUID) -> Integration:
        """Get an integration by ID."""
        return await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)

    async def get_integrations(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Integration], int]:
        """Get integrations with filters."""
        return await self._integration_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            **filters,
        )

    async def update_integration(
        self,
        integration_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Integration:
        """Update an integration."""
        integration = await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)

        # Domain Invariant: Do not allow changing type
        if "type" in kwargs or "provider" in kwargs:
            raise ValidationError("Cannot change integration type or provider")
        if kwargs.get("is_enabled") is False and "status" not in kwargs:
            kwargs["status"] = IntegrationStatus.DISABLED
        if kwargs.get("is_enabled") is True and kwargs.get("status") == IntegrationStatus.DISABLED:
            kwargs["status"] = IntegrationStatus.CONFIGURED

        integration = await self._integration_repo.update(integration, **kwargs)

        logger.info(
            "integration_updated",
            integration_id=str(integration.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return integration

    async def delete_integration(
        self,
        integration_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> None:
        """Delete an integration."""
        integration = await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)
        await self._integration_repo.delete(integration)

        logger.info(
            "integration_deleted",
            integration_id=str(integration.id),
            actor_id=str(actor_id) if actor_id else None,
        )

    # ===== Configuration Operations =====

    async def set_config(
        self,
        integration_id: UUID,
        organization_id: UUID,
        key: str,
        value: str,
        is_secret: bool = False,
    ) -> IntegrationConfig:
        """Set a configuration value."""
        await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)

        return await self._config_repo.set_value(
            integration_id=integration_id,
            key=key,
            value=value,
            is_secret=is_secret,
            organization_id=organization_id,
        )

    async def get_config(
        self,
        integration_id: UUID,
        organization_id: UUID,
        key: str,
    ) -> Optional[str]:
        """Get a configuration value."""
        await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)
        return await self._config_repo.get_value(integration_id, key, organization_id)

    async def get_configs(
        self,
        integration_id: UUID,
        organization_id: UUID,
    ) -> list[IntegrationConfig]:
        """Get all configuration values."""
        await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)
        return await self._config_repo.get_by_integration(integration_id, organization_id)

    # ===== Webhook Operations =====

    async def create_webhook(
        self,
        organization_id: UUID,
        name: str,
        url: str,
        events: list[str],
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Webhook:
        """Create a new webhook."""
        integration_id = kwargs.get("integration_id")
        if integration_id is not None:
            integration = await self._integration_repo.get_by_id_or_raise(
                integration_id,
                organization_id,
            )
            if not integration.is_enabled:
                raise ValidationError("Cannot attach webhook to a disabled integration")

        webhook = await self._webhook_repo.create(
            organization_id=organization_id,
            name=name,
            url=url,
            events=events,
            **kwargs,
        )

        logger.info(
            "webhook_created",
            webhook_id=str(webhook.id),
            organization_id=str(organization_id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return webhook

    async def get_webhook(self, webhook_id: UUID, organization_id: UUID) -> Webhook:
        """Get a webhook by ID."""
        return await self._webhook_repo.get_by_id_or_raise(webhook_id, organization_id)

    async def get_webhooks(
        self,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
        **filters: Any,
    ) -> Tuple[list[Webhook], int]:
        """Get webhooks with filters."""
        return await self._webhook_repo.get_by_organization(
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
            **filters,
        )

    async def update_webhook(
        self,
        webhook_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> Webhook:
        """Update a webhook."""
        webhook = await self._webhook_repo.get_by_id_or_raise(webhook_id, organization_id)
        if "integration_id" in kwargs:
            raise ValidationError("Cannot re-parent a webhook to another integration")
        webhook = await self._webhook_repo.update(webhook, **kwargs)

        logger.info(
            "webhook_updated",
            webhook_id=str(webhook.id),
            actor_id=str(actor_id) if actor_id else None,
        )

        return webhook

    async def delete_webhook(
        self,
        webhook_id: UUID,
        organization_id: UUID,
        actor_id: Optional[UUID] = None,
    ) -> None:
        """Delete a webhook."""
        webhook = await self._webhook_repo.get_by_id_or_raise(webhook_id, organization_id)
        await self._webhook_repo.delete(webhook)

        logger.info(
            "webhook_deleted",
            webhook_id=str(webhook.id),
            actor_id=str(actor_id) if actor_id else None,
        )

    # ===== Webhook Delivery =====

    async def deliver_webhook(
        self,
        webhook_id: UUID,
        organization_id: UUID,
        event: str,
        payload: dict[str, Any],
        idempotency_key: Optional[str] = None,
    ) -> WebhookDelivery:
        """Deliver a webhook event."""
        webhook = await self._webhook_repo.get_by_id_or_raise(webhook_id, organization_id)

        if not webhook.is_active:
            raise ValidationError("Webhook is not active")
        if event not in webhook.events:
            raise ValidationError("Webhook is not subscribed to this event")
        if webhook.integration and not webhook.integration.is_enabled:
            raise ValidationError("Webhook integration is disabled")
        if idempotency_key:
            existing = await self._delivery_repo.get_by_idempotency_key(webhook_id, idempotency_key)
            if existing:
                return existing

        # Create delivery record
        delivery = await self._delivery_repo.create(
            webhook_id=webhook_id,
            event=event,
            payload=payload,
            status=WebhookDeliveryStatus.PENDING,
            idempotency_key=idempotency_key,
        )

        # Execute delivery
        await self._execute_delivery(delivery, webhook)

        return delivery

    async def deliver_event(
        self,
        organization_id: UUID,
        event: str,
        payload: dict[str, Any],
        idempotency_key: Optional[str] = None,
    ) -> list[WebhookDelivery]:
        """Deliver an event to all matching webhooks."""
        webhooks = await self._webhook_repo.get_by_event(organization_id, event)

        deliveries = []
        for webhook in webhooks:
            try:
                scoped_key = f"{idempotency_key}:{webhook.id}" if idempotency_key else None
                delivery = await self.deliver_webhook(
                    webhook.id,
                    organization_id,
                    event,
                    payload,
                    idempotency_key=scoped_key,
                )
                deliveries.append(delivery)
            except Exception as e:
                logger.error(
                    "webhook_delivery_failed",
                    webhook_id=str(webhook.id),
                    event=event,
                    error=str(e),
                )

        return deliveries

    async def _execute_delivery(
        self,
        delivery: WebhookDelivery,
        webhook: Webhook,
    ) -> None:
        """Execute a webhook delivery."""
        try:
            payload = {
                "id": str(delivery.id),
                "event": delivery.event,
                "timestamp": utc_now().isoformat(),
                "data": delivery.payload,
                "webhook_id": str(webhook.id),
            }

            headers = {
                "Content-Type": "application/json",
                "User-Agent": "BizFlow-Webhook/1.0",
                "X-Webhook-ID": str(webhook.id),
                "X-Event-Type": delivery.event,
                "X-Delivery-ID": str(delivery.id),
            }

            if webhook.headers:
                for key, value in webhook.headers.items():
                    if key.lower() not in {"host", "content-length", "authorization", "x-webhook-signature"}:
                        headers[key] = value

            if webhook.secret:
                signature = self._generate_signature(
                    webhook.secret,
                    json.dumps(payload),
                )
                headers["X-Webhook-Signature"] = signature

            async with httpx.AsyncClient(timeout=webhook.timeout_seconds) as client:
                response = await client.post(
                    webhook.url,
                    json=payload,
                    headers=headers,
                )

                if response.status_code >= 400:
                    delivery.mark_failed(
                        error=f"HTTP {response.status_code}: {response.text[:100]}",
                    )
                else:
                    delivery.mark_delivered(
                        status_code=response.status_code,
                        response_body=response.text[:1000],
                    )

        except httpx.TimeoutException:
            delivery.mark_failed("Request timeout")
        except Exception as e:
            delivery.mark_failed(str(e))

        if delivery.status == WebhookDeliveryStatus.FAILED:
            if delivery.attempts < webhook.retry_count:
                backoff = min(60, 2 ** (delivery.attempts) * 5)
                next_retry = utc_now() + timedelta(seconds=backoff)
                delivery.next_retry_at = next_retry
                delivery.status = WebhookDeliveryStatus.RETRYING

        await self._session.flush()

    def _generate_signature(self, secret: str, payload: str) -> str:
        """Generate HMAC signature for webhook payload."""
        return hmac.new(
            secret.encode("utf-8"),
            payload.encode("utf-8"),
            "sha256",
        ).hexdigest()

    async def process_retries(self, limit: int = 100) -> int:
        """Process pending retry deliveries."""
        deliveries = await self._delivery_repo.get_pending_retries(self._clamp_limit(limit))

        processed = 0
        for delivery in deliveries:
            webhook = await self._webhook_repo.get_by_id(delivery.webhook_id)
            if webhook and webhook.is_active:
                await self._execute_delivery(delivery, webhook)
                processed += 1

        return processed

    async def cleanup_old_deliveries(self, days: int = 30) -> int:
        """Clean up old delivery records."""
        return await self._delivery_repo.cleanup_old_deliveries(days)

    # ===== Integration Health =====

    async def check_integration_health(
        self,
        integration_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Check integration health."""
        integration = await self._integration_repo.get_by_id_or_raise(integration_id, organization_id)

        return {
            "integration_id": integration.id,
            "name": integration.name,
            "status": integration.status,
            "is_enabled": integration.is_enabled,
            "last_check": utc_now(),
            "metadata_": integration.metadata_,
            "error": integration.metadata_.get("last_error") if integration.metadata_ else None,
        }

    async def check_all_integrations(
        self,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        """Check health of all integrations."""
        integrations = await self._integration_repo.get_active(organization_id)

        results = []
        for integration in integrations:
            results.append({
                "integration_id": integration.id,
                "name": integration.name,
                "status": integration.status,
                "is_enabled": integration.is_enabled,
                "last_check": utc_now(),
                "error": integration.metadata_.get("last_error") if integration.metadata_ else None,
                "metadata_": integration.metadata_,
            })

        return results

    async def get_webhook_deliveries(
        self,
        webhook_id: UUID,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[list[WebhookDelivery], int]:
        """Get webhook deliveries within the current organization."""
        await self._webhook_repo.get_by_id_or_raise(webhook_id, organization_id)
        return await self._delivery_repo.get_by_webhook(
            webhook_id=webhook_id,
            organization_id=organization_id,
            limit=self._clamp_limit(limit),
            offset=max(0, offset),
        )

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        return max(1, min(limit, MAX_INTEGRATION_QUERY_LIMIT))
