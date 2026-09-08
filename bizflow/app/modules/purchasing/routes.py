"""Purchasing module HTTP routes.

Provides REST API endpoints for purchasing management with strict tenant isolation,
clean service-layer encapsulation, and canonical authorization enforcement.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PurchaseOrderStatus, ReceiptStatus, RequisitionStatus, ReturnStatus
from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import (
    get_actor_context,
    get_current_organization_id,
    get_db,
    require_permission,
)
from app.core.logging import get_logger
from app.modules.access.service import ActorContext
from app.modules.purchasing.schemas import (
    GoodsReceiptCreateRequest,
    GoodsReceiptResponse,
    PurchaseOrderCreateRequest,
    PurchaseOrderDetailResponse,
    PurchaseOrderResponse,
    PurchaseOrderUpdateRequest,
    PurchaseRequisitionCreateRequest,
    PurchaseRequisitionResponse,
    PurchaseRequisitionUpdateRequest,
    PurchaseReturnCreateRequest,
    PurchaseReturnResponse,
    PurchasingSummaryResponse,
)
from app.modules.purchasing.service import PurchasingService

logger = get_logger(__name__)

router = APIRouter(prefix="/purchasing", tags=["Purchasing"])


# ===== Dynamic Local Schemas =====

class ConvertRequisitionToOrderRequest(BaseModel):
    """Payload schema for converting a requisition to a purchase order."""

    supplier_id: UUID = Field(..., description="Target Supplier ID")
    notes: Optional[str] = Field(None, max_length=1000, description="Order notes")
    expected_delivery_date: Optional[datetime] = Field(None, description="Expected delivery date")


# ===== Purchase Requisition Endpoints =====

@router.post(
    "/requisitions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PurchaseRequisitionResponse],
    summary="Create a purchase requisition",
    dependencies=[Depends(require_permission("purchasing.requisition.create"))],
)
async def create_requisition(
    request_data: PurchaseRequisitionCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseRequisitionResponse]:
    """Create a new purchase requisition within tenant context."""
    service = PurchasingService(session)

    requisition = await service.create_requisition(
        organization_id=organization_id,
        title=request_data.title,
        items=[item.model_dump() for item in request_data.items],
        description=request_data.description,
        department=request_data.department,
        priority=request_data.priority,
        required_date=request_data.required_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=PurchaseRequisitionResponse.model_validate(requisition),
        message="Purchase requisition created successfully",
    )


@router.get(
    "/requisitions",
    response_model=APIResponse[dict[str, Any]],
    summary="List purchase requisitions",
    dependencies=[Depends(require_permission("purchasing.requisition.read"))],
)
async def get_requisitions(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[RequisitionStatus] = Query(None, description="Filter by status"),
    requested_by: Optional[UUID] = Query(None, description="Filter by requester"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    search: Optional[str] = Query(None, description="Search by number or title"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List purchase requisitions with paginated response and domain filters."""
    service = PurchasingService(session)

    requisitions, total = await service.get_requisitions(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        requested_by=requested_by,
        priority=priority,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    response_items = [PurchaseRequisitionResponse.model_validate(r) for r in requisitions]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Purchase requisitions retrieved",
    )


@router.get(
    "/requisitions/{requisition_id}",
    response_model=APIResponse[PurchaseRequisitionResponse],
    summary="Get requisition details",
    dependencies=[Depends(require_permission("purchasing.requisition.read"))],
)
async def get_requisition(
    requisition_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseRequisitionResponse]:
    """Get scoped requisition details."""
    service = PurchasingService(session)

    requisition = await service.get_requisition(
        requisition_id=requisition_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchaseRequisitionResponse.model_validate(requisition),
        message="Requisition retrieved",
    )


@router.patch(
    "/requisitions/{requisition_id}",
    response_model=APIResponse[PurchaseRequisitionResponse],
    summary="Update a requisition",
    dependencies=[Depends(require_permission("purchasing.requisition.update"))],
)
async def update_requisition(
    requisition_id: UUID,
    request_data: PurchaseRequisitionUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseRequisitionResponse]:
    """Update a requisition with domain and state validation via service layer."""
    service = PurchasingService(session)

    updated_requisition = await service.update_requisition(
        requisition_id=requisition_id,
        organization_id=organization_id,
        update_data=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=PurchaseRequisitionResponse.model_validate(updated_requisition),
        message="Requisition updated successfully",
    )


@router.post(
    "/requisitions/{requisition_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseRequisitionResponse],
    summary="Approve a requisition",
    dependencies=[Depends(require_permission("purchasing.requisition.approve"))],
)
async def approve_requisition(
    requisition_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseRequisitionResponse]:
    """Approve a requisition using authenticated actor context."""
    service = PurchasingService(session)

    requisition = await service.approve_requisition(
        requisition_id=requisition_id,
        organization_id=organization_id,
        approved_by=actor.actor_id,
    )

    return APIResponse(
        data=PurchaseRequisitionResponse.model_validate(requisition),
        message="Requisition approved successfully",
    )


@router.post(
    "/requisitions/{requisition_id}/convert",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[dict[str, Any]],
    summary="Convert requisition to order",
    dependencies=[Depends(require_permission("purchasing.order.create"))],
)
async def convert_requisition_to_order(
    requisition_id: UUID,
    request_data: ConvertRequisitionToOrderRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Convert a requisition to a purchase order using JSON request payload."""
    service = PurchasingService(session)

    requisition, order = await service.create_order_from_requisition(
        requisition_id=requisition_id,
        organization_id=organization_id,
        supplier_id=request_data.supplier_id,
        notes=request_data.notes,
        expected_delivery_date=request_data.expected_delivery_date,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data={
            "requisition": PurchaseRequisitionResponse.model_validate(requisition),
            "order": PurchaseOrderResponse.model_validate(order),
        },
        message="Requisition converted to order successfully",
    )


# ===== Purchase Order Endpoints =====

@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Create a purchase order",
    dependencies=[Depends(require_permission("purchasing.order.create"))],
)
async def create_order(
    request_data: PurchaseOrderCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Create a purchase order within current tenant boundary."""
    service = PurchasingService(session)

    order = await service.create_order(
        organization_id=organization_id,
        supplier_id=request_data.supplier_id,
        items=[item.model_dump() for item in request_data.items],
        order_type=request_data.order_type,
        expected_delivery_date=request_data.expected_delivery_date,
        currency=request_data.currency,
        shipping_address=request_data.shipping_address,
        billing_address=request_data.billing_address,
        shipping_method=request_data.shipping_method,
        payment_terms=request_data.payment_terms,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(order),
        message="Purchase order created successfully",
    )


@router.get(
    "/orders",
    response_model=APIResponse[dict[str, Any]],
    summary="List purchase orders",
    dependencies=[Depends(require_permission("purchasing.order.read"))],
)
async def get_orders(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[PurchaseOrderStatus] = Query(None, description="Filter by status"),
    supplier_id: Optional[UUID] = Query(None, description="Filter by supplier"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    search: Optional[str] = Query(None, description="Search by number or supplier"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List purchase orders with pagination and multi-criteria filters."""
    service = PurchasingService(session)

    orders, total = await service.get_orders(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        supplier_id=supplier_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    response_items = [PurchaseOrderResponse.model_validate(o) for o in orders]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Purchase orders retrieved",
    )


@router.get(
    "/orders/{order_id}",
    response_model=APIResponse[PurchaseOrderDetailResponse],
    summary="Get order details",
    dependencies=[Depends(require_permission("purchasing.order.read"))],
)
async def get_order(
    order_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderDetailResponse]:
    """Get aggregated order details including receipts and returns."""
    service = PurchasingService(session)

    order_details = await service.get_order_details(
        order_id=order_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchaseOrderDetailResponse.model_validate(order_details),
        message="Order retrieved",
    )


@router.patch(
    "/orders/{order_id}",
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Update an order",
    dependencies=[Depends(require_permission("purchasing.order.update"))],
)
async def update_order(
    order_id: UUID,
    request_data: PurchaseOrderUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Update a purchase order safely via service boundary."""
    service = PurchasingService(session)

    updated_order = await service.update_order(
        order_id=order_id,
        organization_id=organization_id,
        update_data=request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(updated_order),
        message="Order updated successfully",
    )


@router.post(
    "/orders/{order_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Approve an order",
    dependencies=[Depends(require_permission("purchasing.order.approve"))],
)
async def approve_order(
    order_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Approve a purchase order using authenticated actor context."""
    service = PurchasingService(session)

    order = await service.approve_order(
        order_id=order_id,
        organization_id=organization_id,
        approved_by=actor.actor_id,
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(order),
        message="Order approved successfully",
    )


@router.post(
    "/orders/{order_id}/send",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Send order to supplier",
    dependencies=[Depends(require_permission("purchasing.order.update"))],
)
async def send_order(
    order_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Mark an order as sent to supplier via service encapsulation."""
    service = PurchasingService(session)

    order = await service.send_order(
        order_id=order_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(order),
        message="Order sent to supplier successfully",
    )


@router.post(
    "/orders/{order_id}/acknowledge",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Acknowledge order from supplier",
    dependencies=[Depends(require_permission("purchasing.order.update"))],
)
async def acknowledge_order(
    order_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Mark an order as acknowledged by supplier through service layer."""
    service = PurchasingService(session)

    order = await service.acknowledge_order(
        order_id=order_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(order),
        message="Order acknowledged by supplier",
    )


@router.post(
    "/orders/{order_id}/cancel",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseOrderResponse],
    summary="Cancel an order",
    dependencies=[Depends(require_permission("purchasing.order.cancel"))],
)
async def cancel_order(
    order_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseOrderResponse]:
    """Cancel a purchase order safely within current tenant."""
    service = PurchasingService(session)

    order = await service.cancel_order(
        order_id=order_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchaseOrderResponse.model_validate(order),
        message="Order cancelled successfully",
    )


# ===== Goods Receipt Endpoints =====

@router.post(
    "/orders/{order_id}/receipts",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[GoodsReceiptResponse],
    summary="Create goods receipt",
    dependencies=[Depends(require_permission("purchasing.receipt.create"))],
)
async def create_receipt(
    order_id: UUID,
    request_data: GoodsReceiptCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[GoodsReceiptResponse]:
    """Create a goods receipt for a purchase order."""
    service = PurchasingService(session)

    receipt = await service.create_receipt(
        order_id=order_id,
        organization_id=organization_id,
        warehouse_id=request_data.warehouse_id,
        items=[item.model_dump() for item in request_data.items],
        receipt_date=request_data.receipt_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=GoodsReceiptResponse.model_validate(receipt),
        message="Goods receipt created successfully",
    )


@router.get(
    "/receipts",
    response_model=APIResponse[dict[str, Any]],
    summary="List goods receipts",
    dependencies=[Depends(require_permission("purchasing.receipt.read"))],
)
async def get_receipts(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[ReceiptStatus] = Query(None, description="Filter by status"),
    order_id: Optional[UUID] = Query(None, description="Filter by order"),
    warehouse_id: Optional[UUID] = Query(None, description="Filter by warehouse"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List goods receipts with tenant isolation."""
    service = PurchasingService(session)

    receipts, total = await service.get_receipts(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        order_id=order_id,
        warehouse_id=warehouse_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [GoodsReceiptResponse.model_validate(r) for r in receipts]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Goods receipts retrieved",
    )


@router.get(
    "/receipts/{receipt_id}",
    response_model=APIResponse[GoodsReceiptResponse],
    summary="Get receipt details",
    dependencies=[Depends(require_permission("purchasing.receipt.read"))],
)
async def get_receipt(
    receipt_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[GoodsReceiptResponse]:
    """Get scoped goods receipt details."""
    service = PurchasingService(session)

    receipt = await service.get_receipt(
        receipt_id=receipt_id,
        organization_id=organization_id,
    )

    return APIResponse(
        data=GoodsReceiptResponse.model_validate(receipt),
        message="Receipt retrieved",
    )


# ===== Purchase Return Endpoints =====

@router.post(
    "/orders/{order_id}/returns",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PurchaseReturnResponse],
    summary="Create purchase return",
    dependencies=[Depends(require_permission("purchasing.return.create"))],
)
async def create_return(
    order_id: UUID,
    request_data: PurchaseReturnCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseReturnResponse]:
    """Create a purchase return scoped to organization."""
    service = PurchasingService(session)

    return_ = await service.create_return(
        order_id=order_id,
        organization_id=organization_id,
        reason=request_data.reason,
        items=[item.model_dump() for item in request_data.items],
        return_date=request_data.return_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=PurchaseReturnResponse.model_validate(return_),
        message="Purchase return created successfully",
    )


@router.get(
    "/returns",
    response_model=APIResponse[dict[str, Any]],
    summary="List purchase returns",
    dependencies=[Depends(require_permission("purchasing.return.read"))],
)
async def get_returns(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[ReturnStatus] = Query(None, description="Filter by status"),
    supplier_id: Optional[UUID] = Query(None, description="Filter by supplier"),
    order_id: Optional[UUID] = Query(None, description="Filter by order"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List purchase returns via service encapsulation."""
    service = PurchasingService(session)

    returns, total = await service.get_returns(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        supplier_id=supplier_id,
        order_id=order_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [PurchaseReturnResponse.model_validate(r) for r in returns]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Purchase returns retrieved",
    )


@router.post(
    "/returns/{return_id}/approve",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseReturnResponse],
    summary="Approve a return",
    dependencies=[Depends(require_permission("purchasing.return.approve"))],
)
async def approve_return(
    return_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseReturnResponse]:
    """Approve a purchase return using actor session context."""
    service = PurchasingService(session)

    return_ = await service.approve_return(
        return_id=return_id,
        organization_id=organization_id,
        approved_by=actor.actor_id,
    )

    return APIResponse(
        data=PurchaseReturnResponse.model_validate(return_),
        message="Return approved successfully",
    )


@router.post(
    "/returns/{return_id}/credit",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PurchaseReturnResponse],
    summary="Mark return as credited",
    dependencies=[Depends(require_permission("purchasing.return.update"))],
)
async def credit_return(
    return_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchaseReturnResponse]:
    """Mark a return as credited via service encapsulation."""
    service = PurchasingService(session)

    return_ = await service.mark_return_credited(
        return_id=return_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=PurchaseReturnResponse.model_validate(return_),
        message="Return marked as credited",
    )


# ===== Summary Endpoints =====

@router.get(
    "/summary",
    response_model=APIResponse[PurchasingSummaryResponse],
    summary="Get purchasing summary",
    dependencies=[Depends(require_permission("purchasing.summary.read"))],
)
async def get_purchasing_summary(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PurchasingSummaryResponse]:
    """Get purchasing summary metrics scoped to organization."""
    service = PurchasingService(session)

    summary = await service.get_purchase_summary(
        organization_id=organization_id,
    )

    return APIResponse(
        data=PurchasingSummaryResponse(**summary),
        message="Purchasing summary retrieved",
    )
