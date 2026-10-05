"""Billing module HTTP routes.

Provides REST API endpoints for billing management with tenant isolation
and canonical Access authorization.
"""
from __future__ import annotations

from datetime import datetime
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
from app.modules.access.service import ActorContext
from app.modules.billing.enums import InvoiceStatus, PaymentStatus, SubscriptionStatus
from app.modules.billing.schemas import (
    BillingInvoiceCreateRequest,
    BillingInvoiceDetailResponse,
    BillingInvoiceResponse,
    ExternalInvoicePaymentInitializeRequest,
    ExternalInvoicePaymentInitializeResponse,
    ExternalInvoicePaymentVerificationResponse,
    PaymentRequest,
    PaymentResponse,
    SubscriptionCreateRequest,
    SubscriptionDetailResponse,
    SubscriptionPlanCreateRequest,
    SubscriptionPlanDetailResponse,
    SubscriptionPlanResponse,
    SubscriptionPlanUpdateRequest,
    SubscriptionResponse,
    SubscriptionSummaryResponse,
    SubscriptionUpdateRequest,
    SubscriptionUsageResponse,
    UsageLimitResponse,
)
from app.modules.billing.service import BillingService
from app.modules.payments.schemas import PaymentInitializationResponse, PaymentTransactionResponse, PaymentVerificationResponse

logger = get_logger(__name__)

router = APIRouter(prefix="/billing", tags=["Billing"])


# ===== Subscription Plan Endpoints =====

@router.post(
    "/plans",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SubscriptionPlanResponse],
    summary="Create a subscription plan",
    dependencies=[Depends(require_permission("billing.plan.create"))],
)
async def create_plan(
    request_data: SubscriptionPlanCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionPlanResponse]:
    """Create a new subscription plan."""
    service = BillingService(session)

    plan = await service.create_plan(
        organization_id=organization_id,
        name=request_data.name,
        price=request_data.price,
        slug=request_data.slug,
        description=request_data.description,
        billing_period=request_data.billing_period,
        trial_days=request_data.trial_days,
        is_active=request_data.is_active,
        is_default=request_data.is_default,
        features=request_data.features,
        limits=request_data.limits,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=SubscriptionPlanResponse.model_validate(plan),
        message="Subscription plan created successfully",
    )


@router.get(
    "/plans",
    response_model=APIResponse[dict[str, Any]],
    summary="List subscription plans",
    dependencies=[Depends(require_permission("billing.plan.read"))],
)
async def get_plans(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    include_inactive: bool = Query(False, description="Include inactive plans"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List subscription plans."""
    service = BillingService(session)

    plans, total = await service.get_plans(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        include_inactive=include_inactive,
    )

    response_items = [SubscriptionPlanResponse.model_validate(p) for p in plans]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Subscription plans retrieved",
    )


@router.get(
    "/plans/{plan_id}",
    response_model=APIResponse[SubscriptionPlanDetailResponse],
    summary="Get plan details",
    dependencies=[Depends(require_permission("billing.plan.read"))],
)
async def get_plan(
    plan_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionPlanDetailResponse]:
    """Get subscription plan details."""
    service = BillingService(session)

    plan = await service.get_plan(plan_id, organization_id)

    return APIResponse(
        data=SubscriptionPlanDetailResponse.model_validate(plan),
        message="Plan retrieved",
    )


@router.patch(
    "/plans/{plan_id}",
    response_model=APIResponse[SubscriptionPlanResponse],
    summary="Update a plan",
    dependencies=[Depends(require_permission("billing.plan.update"))],
)
async def update_plan(
    plan_id: UUID,
    request_data: SubscriptionPlanUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionPlanResponse]:
    """Update a subscription plan."""
    service = BillingService(session)

    plan = await service.update_plan(
        plan_id=plan_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=SubscriptionPlanResponse.model_validate(plan),
        message="Plan updated successfully",
    )


@router.delete(
    "/plans/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a plan",
    dependencies=[Depends(require_permission("billing.plan.delete"))],
)
async def delete_plan(
    plan_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete a subscription plan."""
    service = BillingService(session)
    await service.delete_plan(plan_id, organization_id=organization_id, actor_id=actor.actor_id)


# ===== Subscription Endpoints =====

@router.post(
    "/subscriptions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[SubscriptionResponse],
    summary="Create a subscription",
    dependencies=[Depends(require_permission("billing.subscription.create"))],
)
async def create_subscription(
    request_data: SubscriptionCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionResponse]:
    """Create a new subscription."""
    service = BillingService(session)

    subscription = await service.create_subscription(
        organization_id=organization_id,
        plan_id=request_data.plan_id,
        customer_id=request_data.customer_id,
        start_date=request_data.start_date,
        trial_end_date=request_data.trial_end_date,
        auto_renew=request_data.auto_renew,
        billing_day=request_data.billing_day,
        currency=request_data.currency,
        discount=request_data.discount,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=SubscriptionResponse.model_validate(subscription),
        message="Subscription created successfully",
    )


@router.get(
    "/subscriptions",
    response_model=APIResponse[dict[str, Any]],
    summary="List subscriptions",
    dependencies=[Depends(require_permission("billing.subscription.read"))],
)
async def get_subscriptions(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[SubscriptionStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    plan_id: Optional[UUID] = Query(None, description="Filter by plan"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List subscriptions with filters."""
    service = BillingService(session)

    subscriptions, total = await service.get_subscriptions(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        plan_id=plan_id,
    )

    response_items = [SubscriptionResponse.model_validate(s) for s in subscriptions]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Subscriptions retrieved",
    )


@router.get(
    "/subscriptions/{subscription_id}",
    response_model=APIResponse[SubscriptionDetailResponse],
    summary="Get subscription details",
    dependencies=[Depends(require_permission("billing.subscription.read"))],
)
async def get_subscription(
    subscription_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionDetailResponse]:
    """Get subscription details with usage and invoices."""
    service = BillingService(session)

    subscription = await service.get_subscription(subscription_id, organization_id)

    usage, _ = await service.get_usage(subscription_id, organization_id)
    invoices, _ = await service.get_invoices(
        organization_id=subscription.organization_id,
        subscription_id=subscription_id,
    )

    response = SubscriptionDetailResponse.model_validate(subscription)
    response.usage = [SubscriptionUsageResponse.model_validate(u) for u in usage]
    response.invoices = [BillingInvoiceResponse.model_validate(i) for i in invoices]
    response.is_active = subscription.is_active()
    response.days_remaining = subscription.days_remaining()
    response.days_in_trial = subscription.days_in_trial()

    return APIResponse(
        data=response,
        message="Subscription retrieved",
    )


@router.patch(
    "/subscriptions/{subscription_id}",
    response_model=APIResponse[SubscriptionResponse],
    summary="Update a subscription",
    dependencies=[Depends(require_permission("billing.subscription.update"))],
)
async def update_subscription(
    subscription_id: UUID,
    request_data: SubscriptionUpdateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionResponse]:
    """Update a subscription."""
    service = BillingService(session)

    subscription = await service.update_subscription(
        subscription_id=subscription_id,
        organization_id=organization_id,
        actor_id=actor.actor_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=SubscriptionResponse.model_validate(subscription),
        message="Subscription updated successfully",
    )


@router.post(
    "/subscriptions/{subscription_id}/cancel",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SubscriptionResponse],
    summary="Cancel a subscription",
    dependencies=[Depends(require_permission("billing.subscription.cancel"))],
)
async def cancel_subscription(
    subscription_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionResponse]:
    """Cancel a subscription."""
    service = BillingService(session)

    subscription = await service.cancel_subscription(subscription_id, organization_id=organization_id, actor_id=actor.actor_id)

    return APIResponse(
        data=SubscriptionResponse.model_validate(subscription),
        message="Subscription cancelled",
    )


@router.post(
    "/subscriptions/{subscription_id}/pause",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SubscriptionResponse],
    summary="Pause a subscription",
    dependencies=[Depends(require_permission("billing.subscription.pause"))],
)
async def pause_subscription(
    subscription_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionResponse]:
    """Pause a subscription."""
    service = BillingService(session)

    subscription = await service.pause_subscription(subscription_id, organization_id=organization_id, actor_id=actor.actor_id)

    return APIResponse(
        data=SubscriptionResponse.model_validate(subscription),
        message="Subscription paused",
    )


@router.post(
    "/subscriptions/{subscription_id}/resume",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SubscriptionResponse],
    summary="Resume a subscription",
    dependencies=[Depends(require_permission("billing.subscription.resume"))],
)
async def resume_subscription(
    subscription_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionResponse]:
    """Resume a paused subscription."""
    service = BillingService(session)

    subscription = await service.resume_subscription(subscription_id, organization_id=organization_id, actor_id=actor.actor_id)

    return APIResponse(
        data=SubscriptionResponse.model_validate(subscription),
        message="Subscription resumed",
    )


# ===== Usage Endpoints =====

@router.get(
    "/subscriptions/{subscription_id}/usage",
    response_model=APIResponse[dict[str, Any]],
    summary="Get subscription usage",
    dependencies=[Depends(require_permission("billing.usage.read"))],
)
async def get_usage(
    subscription_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get usage for a subscription."""
    service = BillingService(session)

    usage, total = await service.get_usage(
        subscription_id=subscription_id,
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )

    response_items = [SubscriptionUsageResponse.model_validate(u) for u in usage]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Usage retrieved",
    )


@router.get(
    "/subscriptions/{subscription_id}/limits",
    response_model=APIResponse[list[UsageLimitResponse]],
    summary="Get usage limits",
    dependencies=[Depends(require_permission("billing.usage.read"))],
)
async def get_usage_limits(
    subscription_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[UsageLimitResponse]]:
    """Get usage limits for a subscription."""
    service = BillingService(session)

    limits = await service.get_usage_limits(subscription_id, organization_id)

    return APIResponse(
        data=[UsageLimitResponse(**l) for l in limits],
        message="Usage limits retrieved",
    )


@router.post(
    "/subscriptions/{subscription_id}/usage/track",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[SubscriptionUsageResponse],
    summary="Track usage",
    dependencies=[Depends(require_permission("billing.usage.track"))],
)
async def track_usage(
    subscription_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    metric: str = Query(..., description="Usage metric"),
    amount: float = Query(1, gt=0, description="Usage amount"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionUsageResponse]:
    """Track usage for a subscription."""
    service = BillingService(session)

    usage = await service.track_usage(
        subscription_id=subscription_id,
        organization_id=organization_id,
        metric=metric,
        amount=amount,
    )

    return APIResponse(
        data=SubscriptionUsageResponse.model_validate(usage),
        message="Usage tracked successfully",
    )


# ===== Invoice Endpoints =====

@router.post(
    "/invoices",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[BillingInvoiceResponse],
    summary="Create an invoice",
    dependencies=[Depends(require_permission("billing.invoice.create"))],
)
async def create_invoice(
    request_data: BillingInvoiceCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BillingInvoiceResponse]:
    """Create a new invoice."""
    service = BillingService(session)

    invoice = await service.create_invoice(
        organization_id=organization_id,
        customer_id=request_data.customer_id,
        items=[item.model_dump() for item in request_data.items],
        subscription_id=request_data.subscription_id,
        due_date=request_data.due_date,
        currency=request_data.currency,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=BillingInvoiceResponse.model_validate(invoice),
        message="Invoice created successfully",
    )


@router.get(
    "/invoices",
    response_model=APIResponse[dict[str, Any]],
    summary="List invoices",
    dependencies=[Depends(require_permission("billing.invoice.read"))],
)
async def get_invoices(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[InvoiceStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    subscription_id: Optional[UUID] = Query(None, description="Filter by subscription"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List invoices with filters."""
    service = BillingService(session)

    invoices, total = await service.get_invoices(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        subscription_id=subscription_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [BillingInvoiceResponse.model_validate(i) for i in invoices]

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
    response_model=APIResponse[BillingInvoiceDetailResponse],
    summary="Get invoice details",
    dependencies=[Depends(require_permission("billing.invoice.read"))],
)
async def get_invoice(
    invoice_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BillingInvoiceDetailResponse]:
    """Get invoice details with payments."""
    service = BillingService(session)

    invoice = await service.get_invoice(invoice_id, organization_id)
    payments, _ = await service.get_payments(
        organization_id=invoice.organization_id,
        invoice_id=invoice_id,
    )

    response = BillingInvoiceDetailResponse.model_validate(invoice)
    response.payments = [PaymentResponse.model_validate(p) for p in payments]

    return APIResponse(
        data=response,
        message="Invoice retrieved",
    )


@router.post(
    "/invoices/{invoice_id}/send",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[BillingInvoiceResponse],
    summary="Send an invoice",
    dependencies=[Depends(require_permission("billing.invoice.send"))],
)
async def send_invoice(
    invoice_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[BillingInvoiceResponse]:
    """Send an invoice to the customer."""
    service = BillingService(session)

    invoice = await service.send_invoice(invoice_id, organization_id=organization_id, actor_id=actor.actor_id)

    return APIResponse(
        data=BillingInvoiceResponse.model_validate(invoice),
        message="Invoice sent successfully",
    )


@router.post(
    "/invoices/{invoice_id}/external-payment/initialize",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ExternalInvoicePaymentInitializeResponse],
    summary="Initialize external payment for a billing invoice",
    dependencies=[Depends(require_permission("billing.payment.create"))],
)
async def initialize_external_invoice_payment(
    invoice_id: UUID,
    request_data: ExternalInvoicePaymentInitializeRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ExternalInvoicePaymentInitializeResponse]:
    """Create and initialize a provider payment for an invoice."""
    service = BillingService(session)
    invoice, transaction, initialization = await service.initialize_external_invoice_payment(
        invoice_id=invoice_id,
        organization_id=organization_id,
        payment_method=request_data.payment_method,
        provider=request_data.provider,
        callback_url=request_data.callback_url,
    )
    return APIResponse(
        data=ExternalInvoicePaymentInitializeResponse(
            invoice=BillingInvoiceResponse.model_validate(invoice),
            payment=PaymentTransactionResponse.model_validate(transaction),
            initialization=PaymentInitializationResponse(**{key: value for key, value in initialization.__dict__.items() if key != "raw"}),
        ),
        message="External invoice payment initialized",
    )


@router.post(
    "/invoices/{invoice_id}/external-payment/{transaction_id}/verify",
    response_model=APIResponse[ExternalInvoicePaymentVerificationResponse],
    summary="Verify external payment for a billing invoice",
    dependencies=[Depends(require_permission("billing.payment.create"))],
)
async def verify_external_invoice_payment(
    invoice_id: UUID,
    transaction_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ExternalInvoicePaymentVerificationResponse]:
    """Verify a provider payment for an invoice and apply billing state."""
    service = BillingService(session)
    invoice, transaction, verification = await service.verify_external_invoice_payment(
        invoice_id=invoice_id,
        transaction_id=transaction_id,
        organization_id=organization_id,
    )
    return APIResponse(
        data=ExternalInvoicePaymentVerificationResponse(
            invoice=BillingInvoiceResponse.model_validate(invoice),
            payment=PaymentTransactionResponse.model_validate(transaction),
            verification=PaymentVerificationResponse(**{key: value for key, value in verification.__dict__.items() if key != "raw"}),
        ),
        message="External invoice payment verified",
    )


# ===== Payment Endpoints =====

@router.post(
    "/payments",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PaymentResponse],
    summary="Record a payment",
    dependencies=[Depends(require_permission("billing.payment.create"))],
)
async def record_payment(
    request_data: PaymentRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentResponse]:
    """Record a payment against an invoice."""
    service = BillingService(session)

    payment = await service.record_payment(
        invoice_id=request_data.invoice_id,
        organization_id=organization_id,
        amount=request_data.amount,
        method=request_data.method,
        transaction_id=request_data.transaction_id,
        payment_date=request_data.payment_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        metadata_=request_data.metadata_,
    )

    return APIResponse(
        data=PaymentResponse.model_validate(payment),
        message="Payment recorded successfully",
    )


@router.get(
    "/payments",
    response_model=APIResponse[dict[str, Any]],
    summary="List payments",
    dependencies=[Depends(require_permission("billing.payment.read"))],
)
async def get_payments(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[PaymentStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """List payments with filters."""
    service = BillingService(session)

    payments, total = await service.get_payments(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [PaymentResponse.model_validate(p) for p in payments]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Payments retrieved",
    )


@router.post(
    "/payments/{payment_id}/refund",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[PaymentResponse],
    summary="Refund a payment",
    dependencies=[Depends(require_permission("billing.payment.refund"))],
)
async def refund_payment(
    payment_id: UUID,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentResponse]:
    """Refund a payment."""
    service = BillingService(session)

    payment = await service.refund_payment(payment_id, organization_id=organization_id, actor_id=actor.actor_id)

    return APIResponse(
        data=PaymentResponse.model_validate(payment),
        message="Payment refunded successfully",
    )


# ===== Summary Endpoints =====

@router.get(
    "/summary",
    response_model=APIResponse[SubscriptionSummaryResponse],
    summary="Get billing summary",
    dependencies=[Depends(require_permission("billing.summary.read"))],
)
async def get_billing_summary(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[SubscriptionSummaryResponse]:
    """Get billing summary for the organization."""
    service = BillingService(session)

    summary = await service.get_summary(
        organization_id=organization_id,
    )

    return APIResponse(
        data=SubscriptionSummaryResponse(**summary),
        message="Billing summary retrieved",
    )
