"""Payments module HTTP routes."""
from __future__ import annotations

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.common.responses import APIResponse
from app.core.dependencies import get_actor_context, get_current_organization_id, get_db, require_permission
from app.modules.access.models import ScopeType
from app.modules.access.service import ActorContext
from app.modules.payments.enums import PaymentProviderCode, PaymentPurpose, PaymentStatus
from app.modules.payments.schemas import (
    OrganizationPaymentConfigResponse,
    OrganizationPaymentConfigRefreshRequest,
    OrganizationPaymentConfigUpsertRequest,
    OrganizationPaymentOnboardingRequest,
    PaymentInitializationResponse,
    PaymentInitializeRequest,
    PaymentReconciliationRunRequest,
    PaymentReconciliationRunResponse,
    PaymentRefundRequest,
    PaymentRefundResponse,
    PaymentTransactionCreateRequest,
    PaymentTransactionDetailResponse,
    PaymentTransactionResponse,
    PaymentVerificationResponse,
    PaymentWebhookProcessResponse,
)
from app.modules.payments.provider import ProviderCustomer
from app.modules.payments.service import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post(
    "/transactions",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PaymentTransactionDetailResponse],
    summary="Create a payment transaction foundation record",
    dependencies=[Depends(require_permission("payments.transaction.create", scope_type=ScopeType.ORGANIZATION))],
)
async def create_transaction(
    request_data: PaymentTransactionCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentTransactionDetailResponse]:
    service = PaymentService(session)
    transaction = await service.create_transaction(
        organization_id=organization_id,
        user_id=request_data.user_id or actor.actor_id,
        order_id=request_data.order_id,
        subscription_id=request_data.subscription_id,
        billing_invoice_id=request_data.billing_invoice_id,
        provider=request_data.provider,
        payment_method=request_data.payment_method,
        payment_purpose=request_data.payment_purpose,
        amount=request_data.amount,
        currency=request_data.currency,
        metadata_=request_data.metadata,
    )
    return APIResponse(data=PaymentTransactionDetailResponse.model_validate(transaction), message="Payment transaction created")


@router.get(
    "/transactions",
    response_model=APIResponse[PaginatedResponse[PaymentTransactionResponse]],
    summary="List payment transactions",
    dependencies=[Depends(require_permission("payments.transaction.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_transactions(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status_filter: Optional[PaymentStatus] = Query(None, alias="status"),
    purpose: Optional[PaymentPurpose] = Query(None),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PaymentTransactionResponse]]:
    service = PaymentService(session)
    transactions, total = await service.list_transactions(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status_filter,
        purpose=purpose,
    )
    return APIResponse(
        data=PaginatedResponse[PaymentTransactionResponse].create(
            items=[PaymentTransactionResponse.model_validate(item) for item in transactions],
            total=total,
            pagination=pagination,
        )
    )


@router.get(
    "/transactions/{transaction_id}",
    response_model=APIResponse[PaymentTransactionDetailResponse],
    summary="Get payment transaction",
    dependencies=[Depends(require_permission("payments.transaction.read", scope_type=ScopeType.ORGANIZATION))],
)
async def get_transaction(
    transaction_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentTransactionDetailResponse]:
    service = PaymentService(session)
    transaction = await service.get_transaction(transaction_id, organization_id)
    return APIResponse(data=PaymentTransactionDetailResponse.model_validate(transaction))


@router.post(
    "/transactions/{transaction_id}/initialize",
    response_model=APIResponse[PaymentInitializationResponse],
    summary="Initialize a transaction with its configured payment provider",
    dependencies=[Depends(require_permission("payments.transaction.update", scope_type=ScopeType.ORGANIZATION))],
)
async def initialize_transaction(
    transaction_id: UUID,
    request_data: PaymentInitializeRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentInitializationResponse]:
    service = PaymentService(session)
    result = await service.initialize_provider_payment(
        transaction_id=transaction_id,
        organization_id=organization_id,
        customer=ProviderCustomer(
            email=request_data.customer.email,
            name=request_data.customer.name,
            phone=request_data.customer.phone,
        ),
        callback_url=request_data.callback_url,
    )
    return APIResponse(data=PaymentInitializationResponse(**{key: value for key, value in result.__dict__.items() if key != "raw"}))


@router.post(
    "/transactions/{transaction_id}/verify",
    response_model=APIResponse[PaymentVerificationResponse],
    summary="Verify a transaction with its configured payment provider",
    dependencies=[Depends(require_permission("payments.transaction.update", scope_type=ScopeType.ORGANIZATION))],
)
async def verify_transaction(
    transaction_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentVerificationResponse]:
    service = PaymentService(session)
    result = await service.verify_provider_payment(transaction_id, organization_id)
    return APIResponse(data=PaymentVerificationResponse(**{key: value for key, value in result.__dict__.items() if key != "raw"}))


@router.post(
    "/transactions/{transaction_id}/refund",
    response_model=APIResponse[PaymentRefundResponse],
    summary="Refund an external payment transaction",
    dependencies=[Depends(require_permission("payments.transaction.update", scope_type=ScopeType.ORGANIZATION))],
)
async def refund_transaction(
    transaction_id: UUID,
    request_data: PaymentRefundRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentRefundResponse]:
    service = PaymentService(session)
    refund = await service.refund_transaction(
        transaction_id=transaction_id,
        organization_id=organization_id,
        amount=request_data.amount,
        reason=request_data.reason,
    )
    return APIResponse(data=PaymentRefundResponse.model_validate(refund), message="Payment refund initiated")


@router.post(
    "/webhooks/{provider_code}",
    response_model=APIResponse[PaymentWebhookProcessResponse],
    summary="Receive and process payment provider webhooks",
)
async def process_webhook(
    provider_code: PaymentProviderCode,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentWebhookProcessResponse]:
    service = PaymentService(session)
    result = await service.process_provider_webhook(
        provider_code=provider_code,
        headers=request.headers,
        body=await request.body(),
    )
    return APIResponse(data=PaymentWebhookProcessResponse(**result), message=result["message"])


@router.get(
    "/refunds",
    response_model=APIResponse[PaginatedResponse[PaymentRefundResponse]],
    summary="List payment refunds",
    dependencies=[Depends(require_permission("payments.transaction.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_refunds(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PaymentRefundResponse]]:
    service = PaymentService(session)
    refunds, total = await service.list_refunds(
        organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=PaginatedResponse[PaymentRefundResponse].create(
            items=[PaymentRefundResponse.model_validate(item) for item in refunds],
            total=total,
            pagination=pagination,
        )
    )


@router.post(
    "/reconciliation/run",
    response_model=APIResponse[PaymentReconciliationRunResponse],
    summary="Run payment reconciliation",
    dependencies=[Depends(require_permission("payments.reconciliation.run", scope_type=ScopeType.ORGANIZATION))],
)
async def run_reconciliation(
    request_data: PaymentReconciliationRunRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaymentReconciliationRunResponse]:
    service = PaymentService(session)
    run = await service.run_reconciliation(
        organization_id=organization_id,
        provider=request_data.provider,
        limit=request_data.limit,
    )
    return APIResponse(data=PaymentReconciliationRunResponse.model_validate(run), message="Payment reconciliation completed")


@router.get(
    "/reconciliation",
    response_model=APIResponse[PaginatedResponse[PaymentReconciliationRunResponse]],
    summary="List payment reconciliation runs",
    dependencies=[Depends(require_permission("payments.reconciliation.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_reconciliation_runs(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PaginatedResponse[PaymentReconciliationRunResponse]]:
    service = PaymentService(session)
    runs, total = await service.list_reconciliation_runs(
        organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return APIResponse(
        data=PaginatedResponse[PaymentReconciliationRunResponse].create(
            items=[PaymentReconciliationRunResponse.model_validate(item) for item in runs],
            total=total,
            pagination=pagination,
        )
    )


@router.get(
    "/configs",
    response_model=APIResponse[list[OrganizationPaymentConfigResponse]],
    summary="List organization payment configurations",
    dependencies=[Depends(require_permission("payments.config.read", scope_type=ScopeType.ORGANIZATION))],
)
async def list_configs(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[OrganizationPaymentConfigResponse]]:
    service = PaymentService(session)
    configs = await service.list_organization_configs(organization_id)
    return APIResponse(data=[OrganizationPaymentConfigResponse.model_validate(item) for item in configs])


@router.post(
    "/configs/onboard",
    response_model=APIResponse[OrganizationPaymentConfigResponse],
    summary="Create provider settlement account configuration",
    dependencies=[Depends(require_permission("payments.config.manage", scope_type=ScopeType.ORGANIZATION))],
)
async def onboard_settlement_account(
    request_data: OrganizationPaymentOnboardingRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationPaymentConfigResponse]:
    service = PaymentService(session)
    config = await service.onboard_organization_settlement_account(
        organization_id=organization_id,
        provider=request_data.provider,
        currency=request_data.currency,
        business_name=request_data.business_name,
        bank_code=request_data.bank_code,
        account_number=request_data.account_number,
        contact_email=request_data.contact_email,
        contact_name=request_data.contact_name,
        contact_phone=request_data.contact_phone,
        country=request_data.country,
        split_type=request_data.split_type,
        split_value=request_data.split_value,
        percentage_charge=request_data.percentage_charge,
        enabled_payment_methods=request_data.enabled_payment_methods,
        is_active=request_data.is_active,
        metadata_=request_data.metadata,
    )
    return APIResponse(data=OrganizationPaymentConfigResponse.model_validate(config), message="Payment settlement account configured")


@router.post(
    "/configs/settlement/refresh",
    response_model=APIResponse[OrganizationPaymentConfigResponse],
    summary="Refresh provider settlement account status",
    dependencies=[Depends(require_permission("payments.config.manage", scope_type=ScopeType.ORGANIZATION))],
)
async def refresh_settlement_account(
    request_data: OrganizationPaymentConfigRefreshRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationPaymentConfigResponse]:
    service = PaymentService(session)
    config = await service.refresh_organization_settlement_account(
        organization_id=organization_id,
        provider=request_data.provider,
        currency=request_data.currency,
    )
    return APIResponse(data=OrganizationPaymentConfigResponse.model_validate(config), message="Payment settlement account refreshed")


@router.put(
    "/configs",
    response_model=APIResponse[OrganizationPaymentConfigResponse],
    summary="Upsert organization payment configuration",
    dependencies=[Depends(require_permission("payments.config.manage", scope_type=ScopeType.ORGANIZATION))],
)
async def upsert_config(
    request_data: OrganizationPaymentConfigUpsertRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[OrganizationPaymentConfigResponse]:
    service = PaymentService(session)
    config = await service.upsert_organization_config(
        organization_id=organization_id,
        provider=request_data.provider,
        provider_merchant_id=request_data.provider_merchant_id,
        subaccount_id=request_data.subaccount_id,
        settlement_status=request_data.settlement_status.value,
        verification_status=request_data.verification_status.value,
        currency=request_data.currency,
        enabled_payment_methods=request_data.enabled_payment_methods,
        is_active=request_data.is_active,
        metadata_=request_data.metadata,
    )
    return APIResponse(data=OrganizationPaymentConfigResponse.model_validate(config), message="Payment configuration saved")
