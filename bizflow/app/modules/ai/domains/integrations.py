"""Integrations specialist tools for BizFlow AI."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.integrations.enums import IntegrationStatus, IntegrationType  # noqa: TC001
from app.modules.integrations.service import IntegrationService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 25
MAX_LIMIT = 100


class IntegrationsInput(BaseModel):
    type: IntegrationType | None = None
    status: IntegrationStatus | None = None
    is_enabled: bool | None = None
    provider: str | None = Field(None, max_length=100)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class WebhooksInput(BaseModel):
    integration_id: UUID | None = None
    is_active: bool | None = None
    event: str | None = Field(None, max_length=120)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class WebhookDeliveriesInput(BaseModel):
    webhook_id: UUID
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid integrations tool arguments: {exc}") from exc


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _integration_summary(integration: Any) -> dict[str, Any]:
    return {
        "id": str(integration.id),
        "name": getattr(integration, "name", None),
        "type": _enum_value(getattr(integration, "type", None)),
        "provider": getattr(integration, "provider", None),
        "status": _enum_value(getattr(integration, "status", None)),
        "is_enabled": getattr(integration, "is_enabled", None),
        "created_at": _iso(getattr(integration, "created_at", None)),
    }


def _webhook_summary(webhook: Any) -> dict[str, Any]:
    return {
        "id": str(webhook.id),
        "integration_id": _uuid(getattr(webhook, "integration_id", None)),
        "name": getattr(webhook, "name", None),
        "events": getattr(webhook, "events", None) or [],
        "is_active": getattr(webhook, "is_active", None),
        "url_host": _host_only(getattr(webhook, "url", None)),
        "created_at": _iso(getattr(webhook, "created_at", None)),
    }


def _delivery_summary(delivery: Any) -> dict[str, Any]:
    return {
        "id": str(delivery.id),
        "webhook_id": _uuid(getattr(delivery, "webhook_id", None)),
        "event_type": getattr(delivery, "event_type", None),
        "status": _enum_value(getattr(delivery, "status", None)),
        "attempt_count": getattr(delivery, "attempt_count", None),
        "response_status": getattr(delivery, "response_status", None),
        "last_attempt_at": _iso(getattr(delivery, "last_attempt_at", None)),
        "created_at": _iso(getattr(delivery, "created_at", None)),
    }


def _host_only(url: str | None) -> str | None:
    if not url:
        return None
    return url.split("//", 1)[-1].split("/", 1)[0]


class ListIntegrationsTool(BaseBizFlowTool):
    name = "list_integrations"
    description = "Lists tenant integrations by type, provider, status, and enabled state."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "integrations.integration.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return IntegrationsInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(IntegrationsInput, arguments)
        filters = params.model_dump(exclude={"limit", "offset"}, exclude_none=True)
        integrations, total = await IntegrationService(db).get_integrations(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            **filters,
        )
        return {
            "total_matching": total,
            "integrations": [_integration_summary(item) for item in integrations],
            "grounding": {"source": "IntegrationService.get_integrations"},
        }


class ListIntegrationWebhooksTool(BaseBizFlowTool):
    name = "list_integration_webhooks"
    description = "Lists tenant outgoing integration webhooks without exposing secrets."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "integrations.webhook.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return WebhooksInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(WebhooksInput, arguments)
        filters = params.model_dump(exclude={"limit", "offset"}, exclude_none=True)
        webhooks, total = await IntegrationService(db).get_webhooks(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            **filters,
        )
        return {
            "total_matching": total,
            "webhooks": [_webhook_summary(item) for item in webhooks],
            "grounding": {
                "source": "IntegrationService.get_webhooks",
                "limitations": ["Webhook URLs are reduced to host names; secrets are not returned."],
            },
        }


class ListWebhookDeliveriesTool(BaseBizFlowTool):
    name = "list_webhook_deliveries"
    description = "Lists webhook delivery attempts and statuses."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "integrations.webhook.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return WebhookDeliveriesInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(WebhookDeliveriesInput, arguments)
        deliveries, total = await IntegrationService(db).get_webhook_deliveries(
            webhook_id=params.webhook_id,
            organization_id=ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total_matching": total,
            "deliveries": [_delivery_summary(item) for item in deliveries],
            "grounding": {"source": "IntegrationService.get_webhook_deliveries"},
        }


tool_registry.register(ListIntegrationsTool())
tool_registry.register(ListIntegrationWebhooksTool())
tool_registry.register(ListWebhookDeliveriesTool())
