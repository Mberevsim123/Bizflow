"""Finance module HTTP routes.

Provides REST API endpoints for financial management with tenant isolation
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
from app.common.enums import AccountType, FinancialPeriodStatus, JournalEntryStatus, PaymentStatus
from app.common.pagination import PaginationParams
from app.common.responses import APIResponse
from app.core.logging import get_logger
from app.modules.access.service import ActorContext
from app.modules.finance.schemas import (
    AccountCreateRequest,
    AccountDetailResponse,
    AccountResponse,
    AccountUpdateRequest,
    FinancialPeriodCloseRequest,
    FinancialPeriodCreateRequest,
    FinancialPeriodResponse,
    JournalEntryCreateRequest,
    JournalEntryDetailResponse,
    JournalEntryPostRequest,
    JournalEntryResponse,
    PayableCreateRequest,
    PayablePaymentRequest,
    PayableResponse,
    ReceivableCreateRequest,
    ReceivablePaymentRequest,
    ReceivableResponse,
    TrialBalanceResponse,
)
from app.modules.finance.service import FinanceService

logger = get_logger(__name__)

router = APIRouter(prefix="/finance", tags=["Finance"])


# ===== Account Endpoints =====

@router.post(
    "/accounts",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[AccountResponse],
    summary="Create an account",
    dependencies=[Depends(require_permission("finance.account.create"))],
)
async def create_account(
    request_data: AccountCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[AccountResponse]:
    """Create a new chart of accounts entry."""
    service = FinanceService(session)

    account = await service.create_account(
        organization_id=organization_id,
        code=request_data.code,
        name=request_data.name,
        account_type=request_data.account_type,
        description=request_data.description,
        parent_id=request_data.parent_id,
        is_active=request_data.is_active,
        is_system=request_data.is_system,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    return APIResponse(
        data=AccountResponse.model_validate(account),
        message="Account created successfully",
    )


@router.get(
    "/accounts",
    response_model=APIResponse[dict],
    summary="List accounts",
    dependencies=[Depends(require_permission("finance.account.read"))],
)
async def get_accounts(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    account_type: Optional[AccountType] = Query(None, description="Filter by account type"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    parent_id: Optional[UUID] = Query(None, description="Filter by parent account"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List accounts with filters."""
    service = FinanceService(session)

    accounts, total = await service.get_accounts(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        account_type=account_type,
        is_active=is_active,
        parent_id=parent_id,
    )

    response_items = [AccountResponse.model_validate(a) for a in accounts]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Accounts retrieved",
    )


@router.get(
    "/accounts/tree",
    response_model=APIResponse[list[AccountDetailResponse]],
    summary="Get account tree",
    dependencies=[Depends(require_permission("finance.account.read"))],
)
async def get_account_tree(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[AccountDetailResponse]]:
    """Get the hierarchical account tree."""
    service = FinanceService(session)

    accounts = await service.get_account_tree(organization_id)

    return APIResponse(
        data=[AccountDetailResponse.model_validate(a) for a in accounts],
        message="Account tree retrieved",
    )


@router.get(
    "/accounts/{account_id}",
    response_model=APIResponse[AccountDetailResponse],
    summary="Get account details",
    dependencies=[Depends(require_permission("finance.account.read"))],
)
async def get_account(
    account_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[AccountDetailResponse]:
    """Get account details with children."""
    service = FinanceService(session)

    account = await service.get_account(account_id, organization_id)

    return APIResponse(
        data=AccountDetailResponse.model_validate(account),
        message="Account retrieved",
    )


@router.patch(
    "/accounts/{account_id}",
    response_model=APIResponse[AccountResponse],
    summary="Update an account",
    dependencies=[Depends(require_permission("finance.account.update"))],
)
async def update_account(
    account_id: UUID,
    request_data: AccountUpdateRequest,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[AccountResponse]:
    """Update an account."""
    service = FinanceService(session)

    updated_account = await service.update_account(
        account_id=account_id,
        organization_id=organization_id,
        **request_data.model_dump(exclude_unset=True),
    )

    return APIResponse(
        data=AccountResponse.model_validate(updated_account),
        message="Account updated successfully",
    )


@router.delete(
    "/accounts/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete an account",
    dependencies=[Depends(require_permission("finance.account.delete"))],
)
async def delete_account(
    account_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> None:
    """Delete an account."""
    service = FinanceService(session)
    await service.delete_account(account_id, organization_id)


# ===== Financial Period Endpoints =====

@router.post(
    "/periods",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[FinancialPeriodResponse],
    summary="Create a financial period",
    dependencies=[Depends(require_permission("finance.period.create"))],
)
async def create_period(
    request_data: FinancialPeriodCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[FinancialPeriodResponse]:
    """Create a new financial period."""
    service = FinanceService(session)

    period = await service.create_period(
        organization_id=organization_id,
        name=request_data.name,
        start_date=request_data.start_date,
        end_date=request_data.end_date,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    return APIResponse(
        data=FinancialPeriodResponse.model_validate(period),
        message="Financial period created successfully",
    )


@router.get(
    "/periods",
    response_model=APIResponse[dict],
    summary="List financial periods",
    dependencies=[Depends(require_permission("finance.period.read"))],
)
async def get_periods(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[FinancialPeriodStatus] = Query(None, description="Filter by status"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List financial periods with filters."""
    service = FinanceService(session)

    periods, total = await service.get_periods(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
    )

    response_items = [FinancialPeriodResponse.model_validate(p) for p in periods]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Financial periods retrieved",
    )


@router.get(
    "/periods/current",
    response_model=APIResponse[Optional[FinancialPeriodResponse]],
    summary="Get current period",
    dependencies=[Depends(require_permission("finance.period.read"))],
)
async def get_current_period(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[Optional[FinancialPeriodResponse]]:
    """Get the current open financial period."""
    service = FinanceService(session)

    period = await service.get_current_period(organization_id)

    if period:
        return APIResponse(
            data=FinancialPeriodResponse.model_validate(period),
            message="Current period retrieved",
        )

    return APIResponse(
        data=None,
        message="No open period found",
    )


@router.post(
    "/periods/{period_id}/close",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[FinancialPeriodResponse],
    summary="Close a financial period",
    dependencies=[Depends(require_permission("finance.period.close"))],
)
async def close_period(
    period_id: UUID,
    request_data: FinancialPeriodCloseRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[FinancialPeriodResponse]:
    """Close a financial period."""
    service = FinanceService(session)
    _ = request_data

    period = await service.close_period(
        period_id=period_id,
        organization_id=organization_id,
        closed_by=actor.actor_id,
    )

    return APIResponse(
        data=FinancialPeriodResponse.model_validate(period),
        message="Financial period closed successfully",
    )


# ===== Journal Entry Endpoints =====

@router.post(
    "/journal-entries",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[JournalEntryResponse],
    summary="Create a journal entry",
    dependencies=[Depends(require_permission("finance.journal.create"))],
)
async def create_journal_entry(
    request_data: JournalEntryCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[JournalEntryResponse]:
    """Create a new journal entry."""
    service = FinanceService(session)

    entry = await service.create_journal_entry(
        organization_id=organization_id,
        period_id=request_data.period_id,
        description=request_data.description,
        lines=[line.model_dump() for line in request_data.lines],
        entry_date=request_data.entry_date,
        reference_type=request_data.reference_type,
        reference_id=request_data.reference_id,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    return APIResponse(
        data=JournalEntryResponse.model_validate(entry),
        message="Journal entry created successfully",
    )


@router.get(
    "/journal-entries",
    response_model=APIResponse[dict],
    summary="List journal entries",
    dependencies=[Depends(require_permission("finance.journal.read"))],
)
async def get_journal_entries(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    period_id: UUID = Query(..., description="Period ID"),
    status: Optional[JournalEntryStatus] = Query(None, description="Filter by status"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List journal entries for a period."""
    service = FinanceService(session)

    entries, total = await service.get_journal_entries(
        organization_id=organization_id,
        period_id=period_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
    )

    response_items = [JournalEntryResponse.model_validate(e) for e in entries]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Journal entries retrieved",
    )


@router.get(
    "/journal-entries/{entry_id}",
    response_model=APIResponse[JournalEntryDetailResponse],
    summary="Get journal entry details",
    dependencies=[Depends(require_permission("finance.journal.read"))],
)
async def get_journal_entry(
    entry_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[JournalEntryDetailResponse]:
    """Get journal entry details."""
    service = FinanceService(session)

    entry = await service.get_journal_entry(entry_id, organization_id)

    return APIResponse(
        data=JournalEntryDetailResponse.model_validate(entry),
        message="Journal entry retrieved",
    )


@router.post(
    "/journal-entries/{entry_id}/post",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[JournalEntryResponse],
    summary="Post a journal entry",
    dependencies=[Depends(require_permission("finance.journal.post"))],
)
async def post_journal_entry(
    entry_id: UUID,
    request_data: JournalEntryPostRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[JournalEntryResponse]:
    """Post a journal entry."""
    service = FinanceService(session)
    _ = request_data

    entry = await service.post_journal_entry(
        organization_id=organization_id,
        entry_id=entry_id,
        posted_by=actor.actor_id,
    )

    return APIResponse(
        data=JournalEntryResponse.model_validate(entry),
        message="Journal entry posted successfully",
    )


@router.post(
    "/journal-entries/{entry_id}/cancel",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[JournalEntryResponse],
    summary="Cancel a journal entry",
    dependencies=[Depends(require_permission("finance.journal.cancel"))],
)
async def cancel_journal_entry(
    entry_id: UUID,
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[JournalEntryResponse]:
    """Cancel a journal entry."""
    service = FinanceService(session)

    entry = await service.cancel_journal_entry(entry_id, organization_id)

    return APIResponse(
        data=JournalEntryResponse.model_validate(entry),
        message="Journal entry cancelled",
    )


# ===== Receivable Endpoints =====

@router.post(
    "/receivables",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[ReceivableResponse],
    summary="Create a receivable",
    dependencies=[Depends(require_permission("finance.receivable.create"))],
)
async def create_receivable(
    request_data: ReceivableCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[ReceivableResponse]:
    """Create a new receivable."""
    service = FinanceService(session)

    receivable = await service.create_receivable(
        organization_id=organization_id,
        customer_id=request_data.customer_id,
        reference_number=request_data.reference_number,
        amount=request_data.amount,
        invoice_id=request_data.invoice_id,
        due_date=request_data.due_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    return APIResponse(
        data=ReceivableResponse.model_validate(receivable),
        message="Receivable created successfully",
    )


@router.get(
    "/receivables",
    response_model=APIResponse[dict],
    summary="List receivables",
    dependencies=[Depends(require_permission("finance.receivable.read"))],
)
async def get_receivables(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[PaymentStatus] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List receivables with filters."""
    service = FinanceService(session)

    receivables, total = await service.get_receivables(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        customer_id=customer_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [ReceivableResponse.model_validate(r) for r in receivables]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Receivables retrieved",
    )


@router.get(
    "/receivables/overdue",
    response_model=APIResponse[list[ReceivableResponse]],
    summary="Get overdue receivables",
    dependencies=[Depends(require_permission("finance.receivable.read"))],
)
async def get_overdue_receivables(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[ReceivableResponse]]:
    """Get all overdue receivables."""
    service = FinanceService(session)

    receivables = await service.get_overdue_receivables(organization_id)

    return APIResponse(
        data=[ReceivableResponse.model_validate(r) for r in receivables],
        message="Overdue receivables retrieved",
    )


@router.post(
    "/receivables/{receivable_id}/pay",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Record receivable payment",
    dependencies=[Depends(require_permission("finance.receivable.pay"))],
)
async def record_receivable_payment(
    receivable_id: UUID,
    request_data: ReceivablePaymentRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Record a payment against a receivable."""
    service = FinanceService(session)

    payment = await service.record_receivable_payment(
        organization_id=organization_id,
        receivable_id=receivable_id,
        amount=request_data.amount,
        payment_method=request_data.payment_method,
        payment_date=request_data.payment_date,
        reference_number=request_data.reference_number,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    receivable = await service.get_receivable(receivable_id, organization_id)

    return APIResponse(
        data={
            "payment": payment,
            "receivable": ReceivableResponse.model_validate(receivable),
        },
        message="Payment recorded successfully",
    )


# ===== Payable Endpoints =====

@router.post(
    "/payables",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[PayableResponse],
    summary="Create a payable",
    dependencies=[Depends(require_permission("finance.payable.create"))],
)
async def create_payable(
    request_data: PayableCreateRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[PayableResponse]:
    """Create a new payable."""
    service = FinanceService(session)

    payable = await service.create_payable(
        organization_id=organization_id,
        supplier_id=request_data.supplier_id,
        reference_number=request_data.reference_number,
        amount=request_data.amount,
        purchase_order_id=request_data.purchase_order_id,
        due_date=request_data.due_date,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    return APIResponse(
        data=PayableResponse.model_validate(payable),
        message="Payable created successfully",
    )


@router.get(
    "/payables",
    response_model=APIResponse[dict],
    summary="List payables",
    dependencies=[Depends(require_permission("finance.payable.read"))],
)
async def get_payables(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    pagination: Annotated[PaginationParams, Depends()],
    status: Optional[PaymentStatus] = Query(None, description="Filter by status"),
    supplier_id: Optional[UUID] = Query(None, description="Filter by supplier"),
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """List payables with filters."""
    service = FinanceService(session)

    payables, total = await service.get_payables(
        organization_id=organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        status=status,
        supplier_id=supplier_id,
        start_date=start_date,
        end_date=end_date,
    )

    response_items = [PayableResponse.model_validate(p) for p in payables]

    return APIResponse(
        data={
            "items": response_items,
            "total": total,
            "page": pagination.page,
            "page_size": pagination.page_size,
            "pages": (total + pagination.page_size - 1) // pagination.page_size if total > 0 else 1,
        },
        message="Payables retrieved",
    )


@router.get(
    "/payables/overdue",
    response_model=APIResponse[list[PayableResponse]],
    summary="Get overdue payables",
    dependencies=[Depends(require_permission("finance.payable.read"))],
)
async def get_overdue_payables(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[list[PayableResponse]]:
    """Get all overdue payables."""
    service = FinanceService(session)

    payables = await service.get_overdue_payables(organization_id)

    return APIResponse(
        data=[PayableResponse.model_validate(p) for p in payables],
        message="Overdue payables retrieved",
    )


@router.post(
    "/payables/{payable_id}/pay",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary="Record payable payment",
    dependencies=[Depends(require_permission("finance.payable.pay"))],
)
async def record_payable_payment(
    payable_id: UUID,
    request_data: PayablePaymentRequest,
    actor: Annotated[ActorContext, Depends(get_actor_context)],
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    session: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    """Record a payment against a payable."""
    service = FinanceService(session)

    payment = await service.record_payable_payment(
        organization_id=organization_id,
        payable_id=payable_id,
        amount=request_data.amount,
        payment_method=request_data.payment_method,
        payment_date=request_data.payment_date,
        reference_number=request_data.reference_number,
        notes=request_data.notes,
        actor_id=actor.actor_id,
        extra_metadata=request_data.extra_metadata,
    )

    payable = await service.get_payable(payable_id, organization_id)

    return APIResponse(
        data={
            "payment": payment,
            "payable": PayableResponse.model_validate(payable),
        },
        message="Payment recorded successfully",
    )


# ===== Trial Balance Endpoints =====

@router.get(
    "/trial-balance",
    response_model=APIResponse[TrialBalanceResponse],
    summary="Get trial balance",
    dependencies=[Depends(require_permission("finance.report.read"))],
)
async def get_trial_balance(
    organization_id: Annotated[UUID, Depends(get_current_organization_id)],
    period_id: UUID = Query(..., description="Period ID"),
    session: AsyncSession = Depends(get_db),
) -> APIResponse[TrialBalanceResponse]:
    """Get the trial balance for a period."""
    service = FinanceService(session)

    trial_balance = await service.get_trial_balance(
        organization_id=organization_id,
        period_id=period_id,
    )

    return APIResponse(
        data=TrialBalanceResponse(**trial_balance),
        message="Trial balance retrieved",
    )
