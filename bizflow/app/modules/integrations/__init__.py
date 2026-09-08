"""Integrations module — third-party provider configuration and webhooks.

This module provides comprehensive integration management including:
- Third-party integration configuration
- OAuth2/OIDC authentication
- Webhook management and delivery
- API key management
- Integration health monitoring
- Webhook event handling
"""

from app.modules.integrations.models import (
    Integration,
    IntegrationConfig,
    Webhook,
    WebhookDelivery,
)
from app.modules.integrations.enums import (
    IntegrationType,
    IntegrationStatus,
    WebhookEvent,
    WebhookDeliveryStatus,
    OAuthProvider,
    SUPPORTED_PROVIDERS,
)
from app.modules.integrations.routes import router
from app.modules.integrations.service import IntegrationService
from app.modules.integrations.repository import (
    IntegrationRepository,
    IntegrationConfigRepository,
    WebhookRepository,
    WebhookDeliveryRepository,
)
from app.modules.integrations.schemas import (
    IntegrationCreateRequest,
    IntegrationUpdateRequest,
    IntegrationResponse,
    IntegrationDetailResponse,
    IntegrationConfigCreateRequest,
    IntegrationConfigResponse,
    WebhookCreateRequest,
    WebhookUpdateRequest,
    WebhookResponse,
    WebhookDeliveryResponse,
    WebhookEventRequest,
    IntegrationHealthResponse,
)

__all__ = [
    # Models
    "Integration",
    "IntegrationConfig",
    "Webhook",
    "WebhookDelivery",
    "IntegrationType",
    "IntegrationStatus",
    "WebhookEvent",
    "WebhookDeliveryStatus",
    "OAuthProvider",
    "SUPPORTED_PROVIDERS",
    # Routes
    "router",
    # Services
    "IntegrationService",
    # Repositories
    "IntegrationRepository",
    "IntegrationConfigRepository",
    "WebhookRepository",
    "WebhookDeliveryRepository",
    # Schemas
    "IntegrationCreateRequest",
    "IntegrationUpdateRequest",
    "IntegrationResponse",
    "IntegrationDetailResponse",
    "IntegrationConfigCreateRequest",
    "IntegrationConfigResponse",
    "WebhookCreateRequest",
    "WebhookUpdateRequest",
    "WebhookResponse",
    "WebhookDeliveryResponse",
    "WebhookEventRequest",
    "IntegrationHealthResponse",
]
