from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.core.exceptions import ConflictError, ResourceNotFoundError, ValidationError
from app.modules.integrations.enums import IntegrationType, WebhookDeliveryStatus
from app.modules.integrations.service import IntegrationService


class FakeSession:
    async def flush(self) -> None:
        return None


class FakeIntegrationRepository:
    def __init__(self, integrations: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.integrations = integrations or {}
        self.created = False
        self.deleted = False
        self.updated_kwargs: dict | None = None

    async def get_by_type(
        self,
        organization_id: UUID,
        integration_type: IntegrationType,
        provider: str | None = None,
        only_enabled: bool = True,
    ):
        for integration in self.integrations.values():
            if (
                integration.organization_id == organization_id
                and integration.type == integration_type
                and (provider is None or integration.provider == provider)
                and (not only_enabled or integration.is_enabled)
            ):
                return integration
        return None

    async def create(self, **kwargs):
        self.created = True
        return SimpleNamespace(id=uuid4(), configs=[], webhooks=[], **kwargs)

    async def get_by_id_or_raise(self, integration_id: UUID, organization_id: UUID | None = None):
        integration = self.integrations.get(integration_id)
        if integration is None or (
            organization_id is not None and integration.organization_id != organization_id
        ):
            raise ResourceNotFoundError("Integration", str(integration_id))
        return integration

    async def update(self, integration, **kwargs):
        self.updated_kwargs = kwargs
        for key, value in kwargs.items():
            setattr(integration, key, value)
        return integration

    async def delete(self, integration) -> None:
        self.deleted = True


class FakeConfigRepository:
    def __init__(self) -> None:
        self.organization_id: UUID | None = None

    async def set_value(self, integration_id: UUID, key: str, value: str, is_secret: bool, organization_id: UUID):
        self.organization_id = organization_id
        return SimpleNamespace(
            id=uuid4(),
            integration_id=integration_id,
            key=key,
            value=value,
            is_secret=is_secret,
        )

    async def get_by_integration(self, integration_id: UUID, organization_id: UUID):
        self.organization_id = organization_id
        return []


class FakeWebhookRepository:
    def __init__(self, webhooks: dict[UUID, SimpleNamespace] | None = None) -> None:
        self.webhooks = webhooks or {}

    async def get_by_id_or_raise(self, webhook_id: UUID, organization_id: UUID | None = None):
        webhook = self.webhooks.get(webhook_id)
        if webhook is None or (organization_id is not None and webhook.organization_id != organization_id):
            raise ResourceNotFoundError("Webhook", str(webhook_id))
        return webhook

    async def get_by_event(self, organization_id: UUID, event: str):
        return [
            webhook
            for webhook in self.webhooks.values()
            if webhook.organization_id == organization_id and webhook.is_active and event in webhook.events
        ]


class FakeDeliveryRepository:
    def __init__(self, existing_delivery=None) -> None:
        self.existing_delivery = existing_delivery
        self.created = False
        self.created_kwargs: dict | None = None

    async def get_by_idempotency_key(self, webhook_id: UUID, idempotency_key: str):
        return self.existing_delivery

    async def create(self, **kwargs):
        self.created = True
        self.created_kwargs = kwargs
        return SimpleNamespace(
            id=uuid4(),
            attempts=0,
            response_status=None,
            response_body=None,
            error=None,
            next_retry_at=None,
            delivered_at=None,
            mark_delivered=lambda status_code, response_body=None: None,
            mark_failed=lambda error, retry_at=None: None,
            **kwargs,
        )


def build_service() -> IntegrationService:
    return IntegrationService(FakeSession())  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_integration_blocks_duplicate_provider_per_tenant() -> None:
    organization_id = uuid4()
    existing = SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        type=IntegrationType.PAYMENT,
        provider="stripe",
        is_enabled=False,
    )
    service = build_service()
    integration_repo = FakeIntegrationRepository({existing.id: existing})
    service._integration_repo = integration_repo

    with pytest.raises(ConflictError):
        await service.create_integration(
            organization_id=organization_id,
            name="Stripe",
            type=IntegrationType.PAYMENT,
            provider="stripe",
        )

    assert integration_repo.created is False


@pytest.mark.asyncio
async def test_config_operations_are_tenant_scoped() -> None:
    organization_id = uuid4()
    integration_id = uuid4()
    integration = SimpleNamespace(
        id=integration_id,
        organization_id=organization_id,
        type=IntegrationType.PAYMENT,
        provider="paystack",
        is_enabled=True,
    )
    service = build_service()
    config_repo = FakeConfigRepository()
    service._integration_repo = FakeIntegrationRepository({integration_id: integration})
    service._config_repo = config_repo

    await service.set_config(
        integration_id=integration_id,
        organization_id=organization_id,
        key="secret_key",
        value="sk_test",
        is_secret=True,
    )

    assert config_repo.organization_id == organization_id


@pytest.mark.asyncio
async def test_update_integration_requires_current_organization_and_immutable_provider() -> None:
    organization_id = uuid4()
    integration_id = uuid4()
    service = build_service()
    service._integration_repo = FakeIntegrationRepository(
        {
            integration_id: SimpleNamespace(
                id=integration_id,
                organization_id=uuid4(),
                type=IntegrationType.EMAIL,
                provider="sendgrid",
                is_enabled=True,
            )
        }
    )

    with pytest.raises(ResourceNotFoundError):
        await service.update_integration(
            integration_id=integration_id,
            organization_id=organization_id,
            name="Updated",
        )

    service._integration_repo = FakeIntegrationRepository(
        {
            integration_id: SimpleNamespace(
                id=integration_id,
                organization_id=organization_id,
                type=IntegrationType.EMAIL,
                provider="sendgrid",
                is_enabled=True,
            )
        }
    )
    with pytest.raises(ValidationError):
        await service.update_integration(
            integration_id=integration_id,
            organization_id=organization_id,
            provider="mailgun",
        )


@pytest.mark.asyncio
async def test_create_webhook_requires_enabled_integration_in_current_tenant() -> None:
    organization_id = uuid4()
    integration_id = uuid4()
    service = build_service()
    service._integration_repo = FakeIntegrationRepository(
        {
            integration_id: SimpleNamespace(
                id=integration_id,
                organization_id=organization_id,
                is_enabled=False,
            )
        }
    )

    with pytest.raises(ValidationError):
        await service.create_webhook(
            organization_id=organization_id,
            name="Hook",
            url="https://example.com/hook",
            events=["order.created"],
            integration_id=integration_id,
        )


@pytest.mark.asyncio
async def test_deliver_webhook_returns_existing_delivery_for_same_idempotency_key() -> None:
    organization_id = uuid4()
    webhook_id = uuid4()
    existing_delivery = SimpleNamespace(
        id=uuid4(),
        webhook_id=webhook_id,
        event="order.created",
        status=WebhookDeliveryStatus.DELIVERED,
        idempotency_key="idem-1",
    )
    service = build_service()
    service._webhook_repo = FakeWebhookRepository(
        {
            webhook_id: SimpleNamespace(
                id=webhook_id,
                organization_id=organization_id,
                is_active=True,
                events=["order.created"],
                integration=None,
            )
        }
    )
    delivery_repo = FakeDeliveryRepository(existing_delivery)
    service._delivery_repo = delivery_repo

    delivery = await service.deliver_webhook(
        webhook_id=webhook_id,
        organization_id=organization_id,
        event="order.created",
        payload={"order_id": "1"},
        idempotency_key="idem-1",
    )

    assert delivery is existing_delivery
    assert delivery_repo.created is False


@pytest.mark.asyncio
async def test_deliver_webhook_rejects_unsubscribed_event() -> None:
    organization_id = uuid4()
    webhook_id = uuid4()
    service = build_service()
    service._webhook_repo = FakeWebhookRepository(
        {
            webhook_id: SimpleNamespace(
                id=webhook_id,
                organization_id=organization_id,
                is_active=True,
                events=["invoice.paid"],
                integration=None,
            )
        }
    )

    with pytest.raises(ValidationError):
        await service.deliver_webhook(
            webhook_id=webhook_id,
            organization_id=organization_id,
            event="order.created",
            payload={},
        )
