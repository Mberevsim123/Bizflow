from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.integrations.enums import IntegrationStatus, IntegrationType, WebhookDeliveryStatus
from app.modules.integrations.schemas import (
    IntegrationConfigCreateRequest,
    IntegrationConfigResponse,
    IntegrationCreateRequest,
    IntegrationResponse,
    WebhookCreateRequest,
    WebhookEventRequest,
)


def test_integration_create_normalizes_provider_and_metadata_alias() -> None:
    request = IntegrationCreateRequest(
        name="  Paystack Main  ",
        type=IntegrationType.PAYMENT,
        provider=" Paystack ",
        metadata={"environment": "live"},
    )

    assert request.name == "Paystack Main"
    assert request.provider == "paystack"
    assert request.metadata_ == {"environment": "live"}
    assert request.model_dump(by_alias=True)["metadata"] == {"environment": "live"}


def test_integration_create_rejects_provider_for_wrong_type() -> None:
    with pytest.raises(PydanticValidationError):
        IntegrationCreateRequest(
            name="Bad Provider",
            type=IntegrationType.EMAIL,
            provider="stripe",
        )


def test_config_request_normalizes_key_and_rejects_blank_value() -> None:
    request = IntegrationConfigCreateRequest(key=" Secret Key ", value=" sk_test ", is_secret=True)

    assert request.key == "secret_key"
    assert request.value == "sk_test"

    with pytest.raises(PydanticValidationError):
        IntegrationConfigCreateRequest(key="api_key", value=" ")


def test_webhook_create_validates_events_headers_and_https() -> None:
    request = WebhookCreateRequest(
        name="  Sales Events  ",
        url="https://example.com/hook",
        events=["order.created", "order.created", "invoice.paid"],
        headers={"X-Trace": " enabled "},
    )

    assert request.name == "Sales Events"
    assert request.events == ["order.created", "invoice.paid"]
    assert request.headers == {"x-trace": "enabled"}

    with pytest.raises(PydanticValidationError):
        WebhookCreateRequest(name="Hook", url="http://example.com/hook", events=["order.created"])

    with pytest.raises(PydanticValidationError):
        WebhookCreateRequest(
            name="Hook",
            url="https://example.com/hook",
            events=["unknown.event"],
        )

    with pytest.raises(PydanticValidationError):
        WebhookCreateRequest(
            name="Hook",
            url="https://example.com/hook",
            events=["order.created"],
            headers={"Authorization": "Bearer token"},
        )


def test_webhook_event_normalizes_event_and_idempotency_key() -> None:
    request = WebhookEventRequest(
        event="ORDER.CREATED",
        payload={"id": "order-1"},
        idempotency_key="  delivery-key  ",
    )

    assert request.event == "order.created"
    assert request.idempotency_key == "delivery-key"


def test_response_metadata_aliases() -> None:
    integration = SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        name="Stripe",
        type=IntegrationType.PAYMENT,
        provider="stripe",
        status=IntegrationStatus.ACTIVE,
        is_enabled=True,
        config={},
        metadata_={"mode": "test"},
        created_at=datetime.now().astimezone(),
        updated_at=datetime.now().astimezone(),
    )
    response = IntegrationResponse.model_validate(integration)

    assert response.metadata_ == {"mode": "test"}
    assert response.model_dump(by_alias=True)["metadata"] == {"mode": "test"}

    config = SimpleNamespace(
        id=uuid4(),
        integration_id=uuid4(),
        key="api_key",
        value="secret",
        is_secret=True,
        metadata_=None,
        created_at=datetime.now().astimezone(),
        updated_at=datetime.now().astimezone(),
    )
    delivery = SimpleNamespace(
        id=uuid4(),
        webhook_id=uuid4(),
        event="order.created",
        response_status=None,
        response_body=None,
        error=None,
        attempts=0,
        status=WebhookDeliveryStatus.PENDING,
        idempotency_key="idem-1",
        next_retry_at=None,
        delivered_at=None,
        created_at=datetime.now().astimezone(),
    )

    assert IntegrationConfigResponse.model_validate(config).value == "secret"
    assert delivery.idempotency_key == "idem-1"
