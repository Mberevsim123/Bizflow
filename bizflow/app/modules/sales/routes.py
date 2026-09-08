"""Sales module HTTP routes.

Provides REST API endpoints for sales management with tenant isolation
and canonical Access authorization.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import InvoiceStatus, SalesOrderStatus, SalesQuotationStatus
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
from app.modules.sales.schemas import (
    InvoiceCreateRequest,
    InvoiceResponse,
    OrderFulfillmentCreateRequest,
    OrderFulfillmentResponse,
    SalesOrderCreateRequest,
    SalesOrderDetailResponse,
    SalesOrderResponse,
    SalesOrderStatusUpdateRequest,
    SalesQuotationConvertRequest,
    SalesQuotationCreateRequest,
    SalesQuotationResponse,
)
from app.modules.sales.service import SalesService

logger = get_logger(__name__)

router = APIRouter(prefix="/sales", tags=["Sales"])


# ===== Quotation Endpoints =====

@router.post(
    "/quotations",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SalesQuotationResponse],
    summary="Create a quotation",
    dependencies=[Depends(require_permission("sales.quotation.create"))],
)
async def create_quotation(
    request_data: SalesQuotationCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SalesQuotationResponse]:
    """Create a new sales quotation."""
    service = SalesService(session)

    quotation = await service.create_quotation(
        organization_id=organization_id,
        customer_id=request_data.customer_id,
        items=[item.model_dump() for item in request_data.items],
        valid_until=request_data.valid_until,
        currency=request_data.currency,
        notes=request_data.notes,
        terms=request_data.terms,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=SalesQuotationResponse.model_validate(quotation),
        message="Quotation created successfully",
    )

@router.get(
    "/quotations",
    response_model=APIResponse[dict[str, Any]],
    summary="List quotations",
    dependencies=[Depends(require_permission("sales.quotation.read"))],
)
async def get_quotations(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[SalesQuotationStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    search: Optional[str] = Query(None, description="Search by number or customer"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List quotations with filters."""
    service = SalesService(session)

    quotations, total = await service.get_quotations(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    response_items = [SalesQuotationResponse.model_validate(q) for q in quotations]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Quotations retrieved",
    )

@router.post(
    "/quotations/{quotation_id}/convert",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict[str, Any]],
    summary="Convert quotation to order",
    dependencies=[Depends(require_permission("sales.quotation.convert"))],
)
async def convert_quotation(
    quotation_id: UUID,
    request_data: SalesQuotationConvertRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Convert a quotation to a sales order."""
    service = SalesService(session)

    quotation, order = await service.convert_quotation_to_order(
        quotation_id=quotation_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        notes=request_data.notes,
        shipping_address=request_data.shipping_address,
        billing_address=request_data.billing_address,
        shipping_method=request_data.shipping_method,
    )

    return APIResponse(
        data={
            "quotation": SalesQuotationResponse.model_validate(quotation),
            "order": SalesOrderResponse.model_validate(order),
        },
        message="Quotation converted to order successfully",
    )


# ===== Order Endpoints =====

@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SalesOrderResponse],
    summary="Create an order",
    dependencies=[Depends(require_permission("sales.order.create"))],
)
async def create_order(
    request_data: SalesOrderCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SalesOrderResponse]:
    """Create a new sales order."""
    service = SalesService(session)

    order = await service.create_order(
        organization_id=organization_id,
        customer_id=request_data.customer_id,
        items=[item.model_dump() for item in request_data.items],
        order_date=request_data.order_date,
        currency=request_data.currency,
        notes=request_data.notes,
        shipping_address=request_data.shipping_address,
        billing_address=request_data.billing_address,
        shipping_method=request_data.shipping_method,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=SalesOrderResponse.model_validate(order),
        message="Order created successfully",
    )


@router.get(
    "/orders",
    response_model=APIResponse[dict[str, Any]],
    summary="List orders",
    dependencies=[Depends(require_permission("sales.order.read"))],
)
async def get_orders(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[SalesOrderStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    search: Optional[str] = Query(None, description="Search by number or customer"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List orders with filters."""
    service = SalesService(session)

    orders, total = await service.get_orders(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    response_items = [SalesOrderResponse.model_validate(o) for o in orders]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Orders retrieved",
    )


@router.get(
    "/orders/{order_id}",
    response_model=APIResponse[SalesOrderDetailResponse],
    summary="Get order details",
    dependencies=[Depends(require_permission("sales.order.read"))],
)
async def get_order(
    order_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SalesOrderDetailResponse]:
    """Get order details with relationships."""
    service = SalesService(session)

    order = await service.get_order(order_id, organization_id)

    response = SalesOrderDetailResponse.model_validate(order)
    response.items = order.items
    response.invoices = order.invoices
    response.fulfillments = order.fulfillments

    return APIResponse(
        data=response,
        message="Order retrieved",
    )


@router.patch(
    "/orders/{order_id}/status",
    response_model=APIResponse[SalesOrderResponse],
    summary="Update order status",
    dependencies=[Depends(require_permission("sales.order.update"))],
)
async def update_order_status(
    order_id: UUID,
    request_data: SalesOrderStatusUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SalesOrderResponse]:
    """Update order status."""
    service = SalesService(session)

    order = await service.update_order_status(
        order_id=order_id,
        organization_id=organization_id,
        status=request_data.status,
        notes=request_data.notes,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=SalesOrderResponse.model_validate(order),
        message="Order status updated successfully",
    )

# ===== Invoice Endpoints =====

@router.post(
    "/orders/{order_id}/invoice",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[InvoiceResponse],
    summary="Create invoice from order",
    dependencies=[Depends(require_permission("sales.invoice.create"))],
)
async def create_invoice_from_order(
    order_id: UUID,
    request_data: InvoiceCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InvoiceResponse]:
    """Create an invoice from a sales order."""
    service = SalesService(session)

    invoice = await service.create_invoice_from_order(
        order_id=order_id,
        organization_id=organization_id,
        due_date=request_data.due_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=InvoiceResponse.model_validate(invoice),
        message="Invoice created successfully",
    )

@router.get(
    "/invoices",
    response_model=APIResponse[dict[str, Any]],
    summary="List invoices",
    dependencies=[Depends(require_permission("sales.invoice.read"))],
)
async def get_invoices(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[InvoiceStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    order_id: Optional[UUID] = Query(None, description="Filter by order"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    search: Optional[str] = Query(None, description="Search by number or customer"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List invoices with filters."""
    service = SalesService(session)

    invoices, total = await service.get_invoices(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        order_id=order_id,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    response_items = [InvoiceResponse.model_validate(i) for i in invoices]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Invoices retrieved",
    )


@router.get(
    "/invoices/{invoice_id}",
    response_model=APIResponse[InvoiceResponse],
    summary="Get invoice details",
    dependencies=[Depends(require_permission("sales.invoice.read"))],
)
async def get_invoice(
    invoice_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InvoiceResponse]:
    """Get invoice details."""
    service = SalesService(session)

    invoice = await service.get_invoice(invoice_id, organization_id)

    return APIResponse(
        data=InvoiceResponse.model_validate(invoice),
        message="Invoice retrieved",
    )


@router.post(
    "/invoices/{invoice_id}/payment",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[InvoiceResponse],
    summary="Record invoice payment",
    dependencies=[Depends(require_permission("sales.invoice.payment"))],
)
async def record_invoice_payment(
    invoice_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    amount: Decimal = Query(..., gt=0, description="Payment amount"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[InvoiceResponse]:
    """Record a payment against an invoice."""
    service = SalesService(session)

    invoice = await service.record_invoice_payment(
        invoice_id=invoice_id,
        organization_id=organization_id,
        amount=amount,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=InvoiceResponse.model_validate(invoice),
        message="Payment recorded successfully",
    )

# ===== Fulfillment Endpoints =====

@router.post(
    "/orders/{order_id}/fulfill",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[OrderFulfillmentResponse],
    summary="Create order fulfillment",
    dependencies=[Depends(require_permission("sales.fulfillment.create"))],
)
async def create_fulfillment(
    order_id: UUID,
    request_data: OrderFulfillmentCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrderFulfillmentResponse]:
    """Create an order fulfillment."""
    service = SalesService(session)

    fulfillment = await service.create_fulfillment(
        order_id=order_id,
        organization_id=organization_id,
        warehouse_id=request_data.warehouse_id,
        items=[item.model_dump() for item in request_data.items],
        shipping_method=request_data.shipping_method,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=OrderFulfillmentResponse.model_validate(fulfillment),
        message="Fulfillment created successfully",
    )


@router.post(
    "/fulfillments/{fulfillment_id}/ship",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[OrderFulfillmentResponse],
    summary="Ship fulfillment",
    dependencies=[Depends(require_permission("sales.fulfillment.ship"))],
)
async def ship_fulfillment(
    fulfillment_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    tracking_number: Optional[str] = Query(None, description="Tracking number"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrderFulfillmentResponse]:
    """Ship an order fulfillment."""
    service = SalesService(session)

    fulfillment = await service.ship_fulfillment(
        fulfillment_id=fulfillment_id,
        organization_id=organization_id,
        tracking_number=tracking_number,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=OrderFulfillmentResponse.model_validate(fulfillment),
        message="Fulfillment shipped successfully",
    )


@router.post(
    "/fulfillments/{fulfillment_id}/deliver",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[OrderFulfillmentResponse],
    summary="Mark fulfillment as delivered",
    dependencies=[Depends(require_permission("sales.fulfillment.deliver"))],
)
async def deliver_fulfillment(
    fulfillment_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrderFulfillmentResponse]:
    """Mark an order fulfillment as delivered."""
    service = SalesService(session)

    fulfillment = await service.receive_fulfillment(
        fulfillment_id=fulfillment_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
    )

    return APIResponse(
        data=OrderFulfillmentResponse.model_validate(fulfillment),
        message="Fulfillment marked as delivered",
    )


# ===== Summary Endpoints =====

@router.get(
    "/summary/orders",
    response_model=APIResponse[dict[str, Any]],
    summary="Get order summary",
    dependencies=[Depends(require_permission("sales.summary.read"))],
)
async def get_order_summary(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get order summary statistics."""
    service = SalesService(session)

    summary = await service.get_order_summary(organization_id)

    return APIResponse(
        data=summary,
        message="Order summary retrieved",
    )
