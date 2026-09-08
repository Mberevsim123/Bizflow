"""Integrations module HTTP routes.

Provides REST API endpoints for integration management and webhooks with tenant
isolation and canonical Access authorization.
"""
from __future__ import annotations

from typing import Annotated, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.access.service import ActorContext
from app.modules.integrations.enums import IntegrationStatus, IntegrationType
from app.modules.integrations.schemas import (
    IntegrationConfigCreateRequest,
    IntegrationConfigResponse,
    IntegrationCreateRequest,
    IntegrationDetailResponse,
    IntegrationHealthResponse,
    IntegrationResponse,
    IntegrationUpdateRequest,
    WebhookCreateRequest,
    WebhookDeliveryResponse,
    WebhookEventRequest,
    WebhookResponse,
    WebhookUpdateRequest,
)
from app.modules.integrations.service import IntegrationService

logger = get_logger(__name__)

router = APIRouter(prefix="/integrations", tags=["Integrations"])


# ===== Integration Endpoints =====

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[IntegrationResponse],
    summary="Create an integration",
    dependencies=[Depends(require_permission("integrations.integration.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_integration(
    request_data: IntegrationCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[IntegrationResponse]:
    """Create a new third-party integration."""
    service = IntegrationService(session)

    integration = await service.create_integration(
        organization_id=organization_id,
        name=request_data.name,
        type=request_data.type,
        provider=request_data.provider,
        config=request_data.config,
        metadata_=request_data.metadata_,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=IntegrationResponse.model_validate(integration),
        message="Integration created successfully",
    )


@router.get(
    "",
    response_model=APIResponse[dict[str, Any]],
    summary="List integrations",
    dependencies=[Depends(require_permission("integrations.integration.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_integrations(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    integration_type: Optional[IntegrationType] = Query(None, description="Filter by type"),
    integration_status: Optional[IntegrationStatus] = Query(None, description="Filter by status", alias="status"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    search: Optional[str] = Query(None, description="Search by name or provider"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List integrations with filters."""
    service = IntegrationService(session)

    integrations, total = await service.get_integrations(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        integration_type=integration_type,
        status=integration_status,
        is_enabled=is_enabled,
        search=search,
    )

    response_items = [IntegrationResponse.model_validate(i) for i in integrations]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Integrations retrieved",
    )


# ===== Webhook Endpoints =====

@router.post(
    "/webhooks",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[WebhookResponse],
    summary="Create a webhook",
    dependencies=[Depends(require_permission("integrations.webhook.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_webhook(
    request_data: WebhookCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WebhookResponse]:
    """Create a new webhook."""
    service = IntegrationService(session)

    webhook = await service.create_webhook(
        organization_id=organization_id,
        name=request_data.name,
        url=request_data.url,
        events=request_data.events,
        integration_id=request_data.integration_id,
        secret=request_data.secret,
        is_active=request_data.is_active,
        retry_count=request_data.retry_count,
        timeout_seconds=request_data.timeout_seconds,
        headers=request_data.headers,
        metadata_=request_data.metadata_,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=WebhookResponse.model_validate(webhook),
        message="Webhook created successfully",
    )


@router.get(
    "/webhooks",
    response_model=APIResponse[dict[str, Any]],
    summary="List webhooks",
    dependencies=[Depends(require_permission("integrations.webhook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_webhooks(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    integration_id: Optional[UUID] = Query(None, description="Filter by integration"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List webhooks with filters."""
    service = IntegrationService(session)

    webhooks, total = await service.get_webhooks(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        is_active=is_active,
        integration_id=integration_id,
    )

    response_items = [WebhookResponse.model_validate(w) for w in webhooks]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Webhooks retrieved",
    )


@router.get(
    "/webhooks/{webhook_id}",
    response_model=APIResponse[WebhookResponse],
    summary="Get webhook details",
    dependencies=[Depends(require_permission("integrations.webhook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_webhook(
    webhook_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WebhookResponse]:
    """Get webhook details."""
    service = IntegrationService(session)

    webhook = await service.get_webhook(webhook_id, organization_id)

    return APIResponse(
        data=WebhookResponse.model_validate(webhook),
        message="Webhook retrieved",
    )


@router.patch(
    "/webhooks/{webhook_id}",
    response_model=APIResponse[WebhookResponse],
    summary="Update a webhook",
    dependencies=[Depends(require_permission("integrations.webhook.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_webhook(
    webhook_id: UUID,
    request_data: WebhookUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WebhookResponse]:
    """Update a webhook."""
    service = IntegrationService(session)

    webhook = await service.update_webhook(
        webhook_id=webhook_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=WebhookResponse.model_validate(webhook),
        message="Webhook updated successfully",
    )


@router.delete(
    "/webhooks/{webhook_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a webhook",
    dependencies=[Depends(require_permission("integrations.webhook.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_webhook(
    webhook_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a webhook."""
    service = IntegrationService(session)
    await service.delete_webhook(webhook_id, organization_id=organization_id, actor_id=actor.actor_id)


@router.post(
    "/webhooks/{webhook_id}/deliver",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[WebhookDeliveryResponse],
    summary="Deliver a webhook event",
    dependencies=[Depends(require_permission("integrations.webhook.trigger", scope_type=ScopeType.ORGANIZATION))],
)
async def deliver_webhook(
    webhook_id: UUID,
    request_data: WebhookEventRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[WebhookDeliveryResponse]:
    """Manually deliver a webhook event."""
    service = IntegrationService(session)

    delivery = await service.deliver_webhook(
        webhook_id=webhook_id,
        organization_id=organization_id,
        event=request_data.event,
        payload=request_data.payload,
        idempotency_key=request_data.idempotency_key,
    )

    return APIResponse(
        data=WebhookDeliveryResponse.model_validate(delivery),
        message="Webhook delivered",
    )


@router.get(
    "/webhooks/{webhook_id}/deliveries",
    response_model=APIResponse[dict[str, Any]],
    summary="Get webhook delivery history",
    dependencies=[Depends(require_permission("integrations.webhook.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_webhook_deliveries(
    webhook_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get delivery history for a webhook."""
    service = IntegrationService(session)

    deliveries, total = await service.get_webhook_deliveries(
        webhook_id=webhook_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = [WebhookDeliveryResponse.model_validate(d) for d in deliveries]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Webhook deliveries retrieved",
    )


@router.post(
    "/webhooks/deliver-event",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[list[WebhookDeliveryResponse]],
    summary="Deliver event to all webhooks",
    dependencies=[Depends(require_permission("integrations.webhook.trigger", scope_type=ScopeType.ORGANIZATION))],
)
async def deliver_event(
    request_data: WebhookEventRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[WebhookDeliveryResponse]]:
    """Deliver an event to all matching webhooks."""
    service = IntegrationService(session)

    deliveries = await service.deliver_event(
        organization_id=organization_id,
        event=request_data.event,
        payload=request_data.payload,
        idempotency_key=request_data.idempotency_key,
    )

    return APIResponse(
        data=[WebhookDeliveryResponse.model_validate(d) for d in deliveries],
        message=f"Event delivered to {len(deliveries)} webhooks",
    )


# ===== Health Endpoints =====

@router.get(
    "/{integration_id}/health",
    response_model=APIResponse[IntegrationHealthResponse],
    summary="Check integration health",
    dependencies=[Depends(require_permission("integrations.health.read", scope_type=ScopeType.ORGANIZATION))],
)
async def check_integration_health(
    integration_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[IntegrationHealthResponse]:
    """Check the health of an integration."""
    service = IntegrationService(session)

    health = await service.check_integration_health(integration_id, organization_id)

    return APIResponse(
        data=IntegrationHealthResponse(**health),
        message="Integration health check completed",
    )


@router.get(
    "/health/all",
    response_model=APIResponse[list[IntegrationHealthResponse]],
    summary="Check all integrations health",
    dependencies=[Depends(require_permission("integrations.health.read", scope_type=ScopeType.ORGANIZATION))],
)
async def check_all_integrations_health(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[IntegrationHealthResponse]]:
    """Check the health of all integrations."""
    service = IntegrationService(session)

    results = await service.check_all_integrations(organization_id)

    return APIResponse(
        data=[IntegrationHealthResponse(**r) for r in results],
        message="All integration health checks completed",
    )


# ===== Integration Config and Detail Endpoints =====

@router.post(
    "/{integration_id}/configs",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[IntegrationConfigResponse],
    summary="Set configuration value",
    dependencies=[Depends(require_permission("integrations.config.manage", scope_type=ScopeType.ORGANIZATION))],
)
async def set_config(
    integration_id: UUID,
    request_data: IntegrationConfigCreateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[IntegrationConfigResponse]:
    """Set a configuration value for an integration."""
    service = IntegrationService(session)

    config = await service.set_config(
        integration_id=integration_id,
        organization_id=organization_id,
        key=request_data.key,
        value=request_data.value,
        is_secret=request_data.is_secret,
    )

    response = IntegrationConfigResponse.model_validate(config)
    if config.is_secret:
        response.value = None

    return APIResponse(
        data=response,
        message="Configuration set successfully",
    )


@router.get(
    "/{integration_id}/configs",
    response_model=APIResponse[list[IntegrationConfigResponse]],
    summary="Get configuration values",
    dependencies=[Depends(require_permission("integrations.config.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_configs(
    integration_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[IntegrationConfigResponse]]:
    """Get all configuration values for an integration."""
    service = IntegrationService(session)

    configs = await service.get_configs(integration_id, organization_id)

    response_items = []
    for config in configs:
        item = IntegrationConfigResponse.model_validate(config)
        if config.is_secret:
            item.value = None
        response_items.append(item)

    return APIResponse(
        data=response_items,
        message="Configurations retrieved",
    )


@router.get(
    "/{integration_id}",
    response_model=APIResponse[IntegrationDetailResponse],
    summary="Get integration details",
    dependencies=[Depends(require_permission("integrations.integration.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_integration(
    integration_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[IntegrationDetailResponse]:
    """Get integration details with configurations and webhooks."""
    service = IntegrationService(session)

    integration = await service.get_integration(integration_id, organization_id)
    configs = await service.get_configs(integration_id, organization_id)
    webhooks, _ = await service.get_webhooks(
        organization_id=organization_id,
        integration_id=integration_id,
    )

    response = IntegrationDetailResponse.model_validate(integration)
    response.configs = []
    for config in configs:
        item = IntegrationConfigResponse.model_validate(config)
        if config.is_secret:
            item.value = None
        response.configs.append(item)
    response.webhooks = [WebhookResponse.model_validate(webhook) for webhook in webhooks]

    return APIResponse(
        data=response,
        message="Integration retrieved",
    )


@router.patch(
    "/{integration_id}",
    response_model=APIResponse[IntegrationResponse],
    summary="Update an integration",
    dependencies=[Depends(require_permission("integrations.integration.update", scope_type=ScopeType.ORGANIZATION))],
)
async def update_integration(
    integration_id: UUID,
    request_data: IntegrationUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[IntegrationResponse]:
    """Update an integration."""
    service = IntegrationService(session)

    integration = await service.update_integration(
        integration_id=integration_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=IntegrationResponse.model_validate(integration),
        message="Integration updated successfully",
    )


@router.delete(
    "/{integration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an integration",
    dependencies=[Depends(require_permission("integrations.integration.delete", scope_type=ScopeType.ORGANIZATION))],
)
async def delete_integration(
    integration_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete an integration."""
    service = IntegrationService(session)
    await service.delete_integration(
        integration_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
    )
