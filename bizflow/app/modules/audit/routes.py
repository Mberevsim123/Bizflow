"""Audit module HTTP routes.

Provides REST API endpoints for querying system and tenant audit trails
with canonical Access authorization.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_user_id,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.logging import get_logger
from app.modules.access.models import ScopeType
from app.modules.audit.enums import AuditAction, AuditEntityType
from app.modules.audit.schemas import AuditFilterRequest, AuditLogDetailResponse, AuditLogResponse
from app.modules.audit.service import AuditService

logger = get_logger(__name__)

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get(
    "/logs",
    response_model=APIResponse[dict[str, Any]],
    summary="Get audit logs",
    dependencies=[Depends(require_permission("audit.log.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_audit_logs(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    action: Optional[AuditAction] = Query(None, description="Filter by action"),
    entity_type: Optional[AuditEntityType] = Query(None, description="Filter by entity type"),
    entity_id: Optional[UUID] = Query(None, description="Filter by entity ID"),
    target_user_id: Optional[UUID] = Query(None, description="Filter by user ID"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get audit logs with filters."""
    service = AuditService(session)
    filters = AuditFilterRequest(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        user_id=target_user_id,
        start_date=start_date,
        end_date=end_date,
        organization_id=organization_id,
    )

    logs, total = await service.get_logs(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        action=filters.action,
        entity_type=filters.entity_type,
        entity_id=filters.entity_id,
        user_id=filters.user_id,
        start_date=filters.start_date,
        end_date=filters.end_date,
    )

    response_items = [AuditLogResponse.model_validate(log) for log in logs]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Audit logs retrieved",
    )


@router.get(
    "/logs/{log_id}",
    response_model=APIResponse[AuditLogDetailResponse],
    summary="Get audit log details",
    dependencies=[Depends(require_permission("audit.log.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_audit_log(
    log_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[AuditLogDetailResponse]:
    """Get one audit log with field-level changes."""
    service = AuditService(session)
    log = await service.get_log(log_id=log_id, organization_id=organization_id)

    return APIResponse(
        data=AuditLogDetailResponse.model_validate(log),
        message="Audit log retrieved",
    )


@router.get(
    "/entity/{entity_type}/{entity_id}",
    response_model=APIResponse[dict[str, Any]],
    summary="Get entity audit logs",
    dependencies=[Depends(require_permission("audit.log.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_entity_audit_logs(
    entity_type: AuditEntityType,
    entity_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get audit logs for a specific entity."""
    service = AuditService(session)

    logs, total = await service.get_entity_logs(
        organization_id=organization_id,
        entity_type=entity_type,
        entity_id=entity_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = [AuditLogResponse.model_validate(log) for log in logs]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Entity audit logs retrieved",
    )


@router.get(
    "/user/{target_user_id}",
    response_model=APIResponse[dict[str, Any]],
    summary="Get user audit logs",
    dependencies=[Depends(require_permission("audit.log.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_user_audit_logs(
    target_user_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get audit logs for a specific user."""
    service = AuditService(session)

    logs, total = await service.get_user_logs(
        organization_id=organization_id,
        target_user_id=target_user_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = [AuditLogResponse.model_validate(log) for log in logs]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="User audit logs retrieved",
    )


@router.get(
    "/export",
    response_model=APIResponse[dict[str, Any]],
    summary="Export audit logs",
    dependencies=[Depends(require_permission("audit.log.export", scope_type=ScopeType.ORGANIZATION))],
)
async def export_audit_logs(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    action: Optional[AuditAction] = Query(None, description="Filter by action"),
    entity_type: Optional[AuditEntityType] = Query(None, description="Filter by entity type"),
    entity_id: Optional[UUID] = Query(None, description="Filter by entity ID"),
    target_user_id: Optional[UUID] = Query(None, description="Filter by user ID"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Export audit logs as a structured payload for compliance tooling."""
    service = AuditService(session)
    filters = AuditFilterRequest(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        user_id=target_user_id,
        start_date=start_date,
        end_date=end_date,
        organization_id=organization_id,
    )

    logs, total = await service.get_logs(
        organization_id=organization_id,
        limit=1000,
        offset=0,
        action=filters.action,
        entity_type=filters.entity_type,
        entity_id=filters.entity_id,
        user_id=filters.user_id,
        start_date=filters.start_date,
        end_date=filters.end_date,
    )
    await service.log_action(
        actor_id=user_id,
        organization_id=organization_id,
        action=AuditAction.EXPORT,
        entity_type=AuditEntityType.AUDIT_LOG,
        entity_id=None,
        metadata={
            "exported_count": len(logs),
            "matching_count": total,
            "filters": filters.model_dump(mode="json", exclude_none=True),
        },
    )

    return APIResponse(
        data={
            "items": [AuditLogResponse.model_validate(log) for log in logs],
            "total": total,
            "exported": len(logs),
        },
        message="Audit logs exported",
    )
