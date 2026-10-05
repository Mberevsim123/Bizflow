"""Inventory module HTTP routes.

Provides REST API endpoints for inventory management with tenant isolation
and canonical Access authorization.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Optional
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
from app.modules.access.service import ActorContext
from app.modules.inventory.schemas import (
    InventoryCountCompleteRequest,
    InventoryCountCreateRequest,
    InventoryCountItemRecordRequest,
    InventoryCountResponse,
    InventoryCountStartRequest,
    InventoryMovementApproveRequest,
    InventoryMovementCreateRequest,
    InventoryMovementRejectRequest,
    InventoryMovementResponse,
    LowStockAlertResolveRequest,
    LowStockAlertResponse,
    StockAdjustmentRequest,
    StockBalanceResponse,
    StockReservationCreateRequest,
    StockReservationFulfillRequest,
    StockReservationResponse,
    StockTransferApproveRequest,
    StockTransferCreateRequest,
    StockTransferReceiveRequest,
    StockTransferResponse,
    StockTransferShipRequest,
)
from app.modules.inventory.service import InventoryService

logger = get_logger(__name__)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


# ===== Stock Balance Endpoints =====

@router.get(
    "/balances",
    response_model=APIResponse[dict],
    summary="Get stock balances",
    dependencies=[Depends(require_permission("inventory.stock.read"))],
)
async def get_stock_balances(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    search: str | None = Query(None, description="Search by product"),
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    product_id: Optional[UUID] = Query(None, description="Filter by product"),
    low_stock_only: bool = Query(False, description="Low stock only"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get stock balances with filters."""
    service = InventoryService(session)

    balances, total = await service.get_stock_balances(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        warehouse_id=warehouse_id,
        product_id=product_id,
        search=search,
        low_stock_only=low_stock_only,
    )

    response_items = [
        StockBalanceResponse.model_validate(balance)
        for balance in balances
    ]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="Stock balances retrieved",
    )


@router.post(
    "/adjust",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Adjust stock",
    dependencies=[Depends(require_permission("inventory.stock.adjust"))],
)
async def adjust_stock(
    request_data: StockAdjustmentRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Adjust stock quantity."""
    service = InventoryService(session)

    balance, movement = await service.adjust_stock(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        warehouse_id=request_data.warehouse_id,
        product_id=request_data.product_id,
        quantity=request_data.quantity,
        reason=request_data.reason,
        variant_id=request_data.variant_id,
        reference_type=request_data.reference_type,
        reference_id=request_data.reference_id,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data={
            "balance": StockBalanceResponse.model_validate(balance),
            "movement": InventoryMovementResponse.model_validate(movement),
        },
        message="Stock adjusted successfully",
    )

# ===== Inventory Movement Endpoints =====

@router.post(
    "/movements",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[InventoryMovementResponse],
    summary="Create inventory movement",
    dependencies=[Depends(require_permission("inventory.movement.create"))],
)
async def create_movement(
    request_data: InventoryMovementCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryMovementResponse]:
    """Create an inventory movement."""
    service = InventoryService(session)

    movement = await service.create_movement(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        warehouse_id=request_data.warehouse_id,
        movement_type=request_data.movement_type,
        items=[item.model_dump() for item in request_data.items],
        description=request_data.description,
        reference_type=request_data.reference_type,
        reference_id=request_data.reference_id,
        movement_date=request_data.movement_date,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=InventoryMovementResponse.model_validate(movement),
        message="Inventory movement created successfully",
    )


@router.get(
    "/movements",
    response_model=APIResponse[dict],
    summary="Get inventory movements",
    dependencies=[Depends(require_permission("inventory.movement.read"))],
)
async def get_movements(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    movement_type: Optional[str] = Query(None, description="Filter by movement type"),
    movement_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get inventory movements with filters."""
    service = InventoryService(session)

    movements, total = await service.get_movements(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        movement_type=movement_type,
        status=movement_status,
        warehouse_id=warehouse_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [InventoryMovementResponse.model_validate(m) for m in movements]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Inventory movements retrieved",
    )


@router.post(
    "/movements/{movement_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InventoryMovementResponse],
    summary="Approve inventory movement",
    dependencies=[Depends(require_permission("inventory.movement.approve"))],
)
async def approve_movement(
    movement_id: UUID,
    request_data: InventoryMovementApproveRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryMovementResponse]:
    """Approve an inventory movement."""
    service = InventoryService(session)

    movement = await service.approve_movement(
        organization_id=organization_id,
        movement_id=movement_id,
        approved_by=actor.actor_id,
    )

    return APIResponse(
        data=InventoryMovementResponse.model_validate(movement),
        message="Inventory movement approved successfully",
    )


@router.post(
    "/movements/{movement_id}/reject",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InventoryMovementResponse],
    summary="Reject inventory movement",
    dependencies=[Depends(require_permission("inventory.movement.reject"))],
)
async def reject_movement(
    movement_id: UUID,
    request_data: InventoryMovementRejectRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryMovementResponse]:
    """Reject an inventory movement."""
    service = InventoryService(session)

    movement = await service.reject_movement(
        organization_id=organization_id,
        movement_id=movement_id,
        rejected_by=actor.actor_id,
        reason=request_data.reason,
    )

    return APIResponse(
        data=InventoryMovementResponse.model_validate(movement),
        message="Inventory movement rejected",
    )


# ===== Stock Reservation Endpoints =====

@router.post(
    "/reservations",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[StockReservationResponse],
    summary="Create stock reservation",
    dependencies=[Depends(require_permission("inventory.reservation.create"))],
)
async def create_reservation(
    request_data: StockReservationCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockReservationResponse]:
    """Create a stock reservation."""
    service = InventoryService(session)

    reservation = await service.create_reservation(
        organization_id=organization_id,
        actor_id=actor.actor_id,
        warehouse_id=request_data.warehouse_id,
        product_id=request_data.product_id,
        reference_type=request_data.reference_type,
        reference_id=request_data.reference_id,
        quantity=request_data.quantity,
        variant_id=request_data.variant_id,
        reference_item_id=request_data.reference_item_id,
        expires_at=request_data.expires_at,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=StockReservationResponse.model_validate(reservation),
        message="Stock reservation created successfully",
    )


@router.get(
    "/reservations",
    response_model=APIResponse[dict],
    summary="Get stock reservations",
    dependencies=[Depends(require_permission("inventory.reservation.read"))],
)
async def get_reservations(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    reservation_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    product_id: Optional[UUID] = Query(None, description="Filter by product"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get stock reservations with filters."""
    service = InventoryService(session)

    reservations, total = await service.get_reservations(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=reservation_status,
        warehouse_id=warehouse_id,
        product_id=product_id,
    )

    response_items = [
        StockReservationResponse.model_validate(reservation)
        for reservation in reservations
    ]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (
                (total + pagination.page_size - 1) // pagination.page_size
                if total > 0
                else 1
            ),
        },
        message="Stock reservations retrieved",
    )


@router.post(
    "/reservations/{reservation_id}/fulfill",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[StockReservationResponse],
    summary="Fulfill stock reservation",
    dependencies=[Depends(require_permission("inventory.reservation.fulfill"))],
)
async def fulfill_reservation(
    reservation_id: UUID,
    request_data: StockReservationFulfillRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockReservationResponse]:
    """Fulfill a stock reservation."""
    service = InventoryService(session)

    reservation = await service.fulfill_reservation(
        organization_id=organization_id,
        reservation_id=reservation_id,
        actor_id=actor.actor_id,
        quantity=request_data.quantity,
    )

    return APIResponse(
        data=StockReservationResponse.model_validate(reservation),
        message="Stock reservation fulfilled successfully",
    )


@router.post(
    "/reservations/{reservation_id}/cancel",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[StockReservationResponse],
    summary="Cancel stock reservation",
    dependencies=[Depends(require_permission("inventory.reservation.cancel"))],
)
async def cancel_reservation(
    reservation_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockReservationResponse]:
    """Cancel a stock reservation."""
    service = InventoryService(session)

    reservation = await service.cancel_reservation(
        organization_id=organization_id,
        reservation_id=reservation_id,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=StockReservationResponse.model_validate(reservation),
        message="Stock reservation cancelled",
    )


# ===== Stock Transfer Endpoints =====

@router.post(
    "/transfers",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[StockTransferResponse],
    summary="Create stock transfer",
    dependencies=[Depends(require_permission("inventory.transfer.create"))],
)
async def create_transfer(
    request_data: StockTransferCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockTransferResponse]:
    """Create a stock transfer."""
    service = InventoryService(session)

    transfer = await service.create_transfer(
        organization_id=organization_id,
        requested_by=actor.actor_id,
        source_warehouse_id=request_data.source_warehouse_id,
        destination_warehouse_id=request_data.destination_warehouse_id,
        items=[item.model_dump() for item in request_data.items],
        description=request_data.description,
        expected_delivery_date=request_data.expected_delivery_date,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=StockTransferResponse.model_validate(transfer),
        message="Stock transfer created successfully",
    )


@router.post(
    "/transfers/{transfer_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[StockTransferResponse],
    summary="Approve stock transfer",
    dependencies=[Depends(require_permission("inventory.transfer.approve"))],
)
async def approve_transfer(
    transfer_id: UUID,
    request_data: StockTransferApproveRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockTransferResponse]:
    """Approve a stock transfer."""
    service = InventoryService(session)

    transfer = await service.approve_transfer(
        organization_id=organization_id,
        transfer_id=transfer_id,
        approved_by=actor.actor_id,
    )

    return APIResponse(
        data=StockTransferResponse.model_validate(transfer),
        message="Stock transfer approved successfully",
    )


@router.post(
    "/transfers/{transfer_id}/ship",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[StockTransferResponse],
    summary="Ship stock transfer",
    dependencies=[Depends(require_permission("inventory.transfer.ship"))],
)
async def ship_transfer(
    transfer_id: UUID,
    request_data: StockTransferShipRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockTransferResponse]:
    """Ship a stock transfer."""
    service = InventoryService(session)

    transfer = await service.ship_transfer(
        organization_id=organization_id,
        transfer_id=transfer_id,
        shipped_by=actor.actor_id,
        items=request_data.items,
    )

    return APIResponse(
        data=StockTransferResponse.model_validate(transfer),
        message="Stock transfer shipped successfully",
    )


@router.post(
    "/transfers/{transfer_id}/receive",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[StockTransferResponse],
    summary="Receive stock transfer",
    dependencies=[Depends(require_permission("inventory.transfer.receive"))],
)
async def receive_transfer(
    transfer_id: UUID,
    request_data: StockTransferReceiveRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[StockTransferResponse]:
    """Receive a stock transfer."""
    service = InventoryService(session)

    transfer = await service.receive_transfer(
        organization_id=organization_id,
        transfer_id=transfer_id,
        received_by=actor.actor_id,
        items=request_data.items,
    )

    return APIResponse(
        data=StockTransferResponse.model_validate(transfer),
        message="Stock transfer received successfully",
    )


@router.get(
    "/transfers",
    response_model=APIResponse[dict],
    summary="Get stock transfers",
    dependencies=[Depends(require_permission("inventory.transfer.read"))],
)
async def get_transfers(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    transfer_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    source_warehouse_id: Optional[UUID] = Query(None, description="Filter by source warehouse"),
    destination_warehouse_id: Optional[UUID] = Query(None, description="Filter by destination warehouse"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get stock transfers with filters."""
    service = InventoryService(session)

    transfers, total = await service.get_transfers(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=transfer_status,
        source_warehouse_id=source_warehouse_id,
        destination_warehouse_id=destination_warehouse_id,
    )

    response_items = [StockTransferResponse.model_validate(t) for t in transfers]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Stock transfers retrieved",
    )


# ===== Inventory Count Endpoints =====

@router.post(
    "/counts",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[InventoryCountResponse],
    summary="Create inventory count",
    dependencies=[Depends(require_permission("inventory.count.create"))],
)
async def create_count(
    request_data: InventoryCountCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryCountResponse]:
    """Create an inventory count."""
    service = InventoryService(session)

    count = await service.create_count(
        organization_id=organization_id,
        created_by=actor.actor_id,
        warehouse_id=request_data.warehouse_id,
        items=[item.model_dump() for item in request_data.items],
        count_type=request_data.count_type,
        description=request_data.description,
        scheduled_date=request_data.scheduled_date,
        metadata=request_data.metadata,
    )

    return APIResponse(
        data=InventoryCountResponse.model_validate(count),
        message="Inventory count created successfully",
    )


@router.post(
    "/counts/{count_id}/start",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InventoryCountResponse],
    summary="Start inventory count",
    dependencies=[Depends(require_permission("inventory.count.start"))],
)
async def start_count(
    count_id: UUID,
    request_data: InventoryCountStartRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryCountResponse]:
    """Start an inventory count."""
    service = InventoryService(session)

    count = await service.start_count(
        organization_id=organization_id,
        count_id=count_id,
        started_by=actor.actor_id,
    )

    return APIResponse(
        data=InventoryCountResponse.model_validate(count),
        message="Inventory count started successfully",
    )


@router.post(
    "/counts/{count_id}/items",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InventoryCountResponse],
    summary="Record count items",
    dependencies=[Depends(require_permission("inventory.count.record"))],
)
async def record_count_items(
    count_id: UUID,
    request_data: list[InventoryCountItemRecordRequest],
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryCountResponse]:
    """Record counted quantities for inventory count."""
    service = InventoryService(session)

    count = await service.record_count_items(
        organization_id=organization_id,
        count_id=count_id,
        counted_by=actor.actor_id,
        items=[item.model_dump() for item in request_data],
    )

    return APIResponse(
        data=InventoryCountResponse.model_validate(count),
        message="Count items recorded successfully",
    )


@router.post(
    "/counts/{count_id}/complete",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InventoryCountResponse],
    summary="Complete inventory count",
    dependencies=[Depends(require_permission("inventory.count.complete"))],
)
async def complete_count(
    count_id: UUID,
    request_data: InventoryCountCompleteRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InventoryCountResponse]:
    """Complete an inventory count."""
    service = InventoryService(session)

    count = await service.complete_count(
        organization_id=organization_id,
        count_id=count_id,
        completed_by=actor.actor_id,
        apply_adjustments=request_data.apply_adjustments,
        items=[item.model_dump() for item in request_data.items],
    )

    return APIResponse(
        data=InventoryCountResponse.model_validate(count),
        message="Inventory count completed successfully",
    )


@router.get(
    "/counts",
    response_model=APIResponse[dict],
    summary="Get inventory counts",
    dependencies=[Depends(require_permission("inventory.count.read"))],
)
async def get_counts(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    count_status: Optional[str] = Query(None, description="Filter by status", alias="status"),
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get inventory counts with filters."""
    service = InventoryService(session)

    counts, total = await service.get_counts(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=count_status,
        warehouse_id=warehouse_id,
    )

    response_items = [InventoryCountResponse.model_validate(c) for c in counts]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Inventory counts retrieved",
    )


# ===== Low Stock Alert Endpoints =====

@router.get(
    "/alerts",
    response_model=APIResponse[dict],
    summary="Get low stock alerts",
    dependencies=[Depends(require_permission("inventory.alert.read"))],
)
async def get_alerts(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    unresolved_only: bool = Query(True, description="Unresolved alerts only"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Get low stock alerts."""
    service = InventoryService(session)

    alerts, total = await service.get_alerts(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        unresolved_only=unresolved_only,
    )

    response_items = [LowStockAlertResponse.model_validate(a) for a in alerts]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Low stock alerts retrieved",
    )

@router.post(
    "/alerts/{alert_id}/resolve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[LowStockAlertResponse],
    summary="Resolve low stock alert",
    dependencies=[Depends(require_permission("inventory.alert.resolve"))],
)
async def resolve_alert(
    alert_id: UUID,
    request_data: LowStockAlertResolveRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[LowStockAlertResponse]:
    """Resolve a low stock alert."""
    service = InventoryService(session)

    alert = await service.resolve_alert(
        organization_id=organization_id,
        alert_id=alert_id,
        resolved_by=actor.actor_id,
    )

    return APIResponse(
        data=LowStockAlertResponse.model_validate(alert),
        message="Low stock alert resolved successfully",
    )
