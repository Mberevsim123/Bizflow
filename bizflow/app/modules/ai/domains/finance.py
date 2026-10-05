"""Finance specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import datetime  # noqa: TC003 - Pydantic resolves this at runtime.
from typing import TYPE_CHECKING, Any, Literal
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import (
    AccountType,
    FinancialPeriodStatus,
    PaymentStatus,
)
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.finance.service import FinanceService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 25
MAX_LIMIT = 100
FinanceDirection = Literal["receivables", "payables"]
PaymentStatusFilter = PaymentStatus | Literal["all"]


class ReceivablesInput(BaseModel):
    """Schema for accounts receivable inspection."""

    status: PaymentStatusFilter | None = None
    customer_id: UUID | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    include_overdue: bool = True
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_date_range(self) -> ReceivablesInput:
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class PayablesInput(BaseModel):
    """Schema for accounts payable inspection."""

    status: PaymentStatusFilter | None = None
    supplier_id: UUID | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    include_overdue: bool = True
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_date_range(self) -> PayablesInput:
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class AccountsInput(BaseModel):
    """Schema for chart of accounts inspection."""

    account_type: AccountType | None = None
    is_active: bool | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class PeriodsInput(BaseModel):
    """Schema for financial period inspection."""

    status: FinancialPeriodStatus | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class TrialBalanceInput(BaseModel):
    """Schema for trial-balance inspection."""

    period_id: UUID

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid finance tool arguments: {exc}") from exc


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


def _decimal(value: Any) -> float:
    return float(value or 0)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _receivable_summary(item: Any) -> dict[str, Any]:
    return {
        "receivable_id": str(item.id),
        "organization_id": _uuid(getattr(item, "organization_id", None)),
        "reference_number": getattr(item, "reference_number", None),
        "customer_id": _uuid(getattr(item, "customer_id", None)),
        "invoice_id": _uuid(getattr(item, "invoice_id", None)),
        "status": _enum_value(getattr(item, "status", None)),
        "amount": _decimal(getattr(item, "amount", None)),
        "amount_paid": _decimal(getattr(item, "amount_paid", None)),
        "balance": _decimal(getattr(item, "balance", None)),
        "due_date": _iso(getattr(item, "due_date", None)),
        "is_overdue": bool(item.is_overdue()) if hasattr(item, "is_overdue") else None,
    }


def _payable_summary(item: Any) -> dict[str, Any]:
    return {
        "payable_id": str(item.id),
        "organization_id": _uuid(getattr(item, "organization_id", None)),
        "reference_number": getattr(item, "reference_number", None),
        "supplier_id": _uuid(getattr(item, "supplier_id", None)),
        "purchase_order_id": _uuid(getattr(item, "purchase_order_id", None)),
        "status": _enum_value(getattr(item, "status", None)),
        "amount": _decimal(getattr(item, "amount", None)),
        "amount_paid": _decimal(getattr(item, "amount_paid", None)),
        "balance": _decimal(getattr(item, "balance", None)),
        "due_date": _iso(getattr(item, "due_date", None)),
        "is_overdue": bool(item.is_overdue()) if hasattr(item, "is_overdue") else None,
    }


def _account_summary(account: Any) -> dict[str, Any]:
    return {
        "id": str(account.id),
        "organization_id": str(account.organization_id),
        "parent_id": _uuid(getattr(account, "parent_id", None)),
        "code": getattr(account, "code", None),
        "name": getattr(account, "name", None),
        "account_type": _enum_value(getattr(account, "account_type", None)),
        "is_active": getattr(account, "is_active", None),
        "is_system": getattr(account, "is_system", None),
        "normal_balance": getattr(account, "normal_balance", None),
    }


def _period_summary(period: Any) -> dict[str, Any]:
    return {
        "id": str(period.id),
        "organization_id": str(period.organization_id),
        "name": getattr(period, "name", None),
        "status": _enum_value(getattr(period, "status", None)),
        "start_date": _iso(getattr(period, "start_date", None)),
        "end_date": _iso(getattr(period, "end_date", None)),
        "closed_at": _iso(getattr(period, "closed_at", None)),
        "closed_by": _uuid(getattr(period, "closed_by", None)),
    }


def _money_total(items: list[dict[str, Any]], key: str = "balance") -> float:
    return round(sum(float(item.get(key) or 0) for item in items), 2)


class GetOutstandingInvoicesSummaryTool(BaseBizFlowTool):
    """Retrieve summary of receivables exposure."""

    name = "get_outstanding_invoices_summary"
    description = "Retrieves tenant accounts receivable totals and overdue exposure."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.invoice.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(ReceivablesInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(ReceivablesInput, arguments)
        service = FinanceService(db)
        status = None if params.status == "all" else params.status
        receivables, total = await service.get_receivables(
            organization_id=ctx.organization_id,
            status=status,
            customer_id=params.customer_id,
            start_date=params.start_date,
            end_date=params.end_date,
            limit=params.limit,
            offset=params.offset,
        )
        overdue = (
            await service.get_overdue_receivables(ctx.organization_id)
            if params.include_overdue
            else []
        )
        sample = [_receivable_summary(item) for item in receivables]
        overdue_sample = [_receivable_summary(item) for item in overdue]
        return {
            "total_matching": total,
            "returned_items": len(sample),
            "receivables": sample,
            "summary": {
                "total_matching": total,
                "returned_items": len(sample),
                "outstanding_amount": _money_total(sample),
                "returned_balance": _money_total(sample),
                "returned_amount": _money_total(sample, key="amount"),
                "overdue_count": len(overdue_sample),
                "overdue_balance": _money_total(overdue_sample),
                "overdue_amount": _money_total(overdue_sample),
            },
            "grounding": {
                "source": "FinanceService.get_receivables",
                "limitations": [
                    "Returned totals are based on the requested page of records.",
                    "No cash-flow forecast is inferred beyond returned balances.",
                ],
            },
        }


class GetPayablesSummaryTool(BaseBizFlowTool):
    """Retrieve summary of payables exposure."""

    name = "get_payables_summary"
    description = "Retrieves tenant accounts payable totals and overdue exposure."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.payable.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PayablesInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(PayablesInput, arguments)
        service = FinanceService(db)
        status = None if params.status == "all" else params.status
        payables, total = await service.get_payables(
            organization_id=ctx.organization_id,
            status=status,
            supplier_id=params.supplier_id,
            start_date=params.start_date,
            end_date=params.end_date,
            limit=params.limit,
            offset=params.offset,
        )
        overdue = (
            await service.get_overdue_payables(ctx.organization_id)
            if params.include_overdue
            else []
        )
        sample = [_payable_summary(item) for item in payables]
        overdue_sample = [_payable_summary(item) for item in overdue]
        return {
            "total_matching": total,
            "returned_items": len(sample),
            "payables": sample,
            "summary": {
                "returned_balance": _money_total(sample),
                "returned_amount": _money_total(sample, key="amount"),
                "overdue_count": len(overdue_sample),
                "overdue_balance": _money_total(overdue_sample),
            },
            "grounding": {
                "source": "FinanceService.get_payables",
                "limitations": [
                    "Returned totals are based on the requested page of records.",
                    "No payment recommendation is made by this read-only tool.",
                ],
            },
        }


class AnalyzeCashExposureTool(BaseBizFlowTool):
    """Compare receivable and payable balances from returned service data."""

    name = "analyze_cash_exposure"
    description = "Compares open receivables and payables balances using tenant finance records."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.report.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}, "additionalProperties": False}

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        _ = arguments
        service = FinanceService(db)
        receivables, receivable_total = await service.get_receivables(
            organization_id=ctx.organization_id,
            limit=MAX_LIMIT,
        )
        payables, payable_total = await service.get_payables(
            organization_id=ctx.organization_id,
            limit=MAX_LIMIT,
        )
        receivable_rows = [_receivable_summary(item) for item in receivables]
        payable_rows = [_payable_summary(item) for item in payables]
        receivable_balance = _money_total(receivable_rows)
        payable_balance = _money_total(payable_rows)
        return {
            "analysis": {
                "receivable_records_matching": receivable_total,
                "payable_records_matching": payable_total,
                "sampled_receivable_balance": receivable_balance,
                "sampled_payable_balance": payable_balance,
                "sampled_net_exposure": round(receivable_balance - payable_balance, 2),
            },
            "grounding": {
                "source": "FinanceService.get_receivables + FinanceService.get_payables",
                "limitations": [
                    "Exposure is based on returned records, not bank balances.",
                    "This is not a liquidity forecast and does not schedule payments.",
                ],
            },
        }


class ListFinanceAccountsTool(BaseBizFlowTool):
    """List chart of accounts records."""

    name = "list_finance_accounts"
    description = "Lists tenant chart-of-accounts entries by type and active state."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.account.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(AccountsInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(AccountsInput, arguments)
        accounts, total = await FinanceService(db).get_accounts(
            organization_id=ctx.organization_id,
            account_type=params.account_type,
            is_active=params.is_active,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total": total,
            "count": len(accounts),
            "accounts": [_account_summary(account) for account in accounts],
            "grounding": {"source": "FinanceService.get_accounts"},
        }


class ListFinancialPeriodsTool(BaseBizFlowTool):
    """List financial periods."""

    name = "list_financial_periods"
    description = "Lists tenant financial periods by status."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.period.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PeriodsInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(PeriodsInput, arguments)
        periods, total = await FinanceService(db).get_periods(
            organization_id=ctx.organization_id,
            status=params.status,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total": total,
            "count": len(periods),
            "periods": [_period_summary(period) for period in periods],
            "grounding": {"source": "FinanceService.get_periods"},
        }


class GetTrialBalanceTool(BaseBizFlowTool):
    """Retrieve trial balance for a tenant financial period."""

    name = "get_trial_balance"
    description = "Retrieves the trial balance for a tenant-owned financial period."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "finance.report.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(TrialBalanceInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(TrialBalanceInput, arguments)
        report = await FinanceService(db).get_trial_balance(
            organization_id=ctx.organization_id,
            period_id=params.period_id,
        )
        return {
            "period_id": str(params.period_id),
            "trial_balance": report,
            "grounding": {
                "source": "FinanceService.get_trial_balance",
                "limitations": [
                    "Trial balance reflects posted account balances for the requested period.",
                    "No adjusting journal entry is created by this tool.",
                ],
            },
        }


tool_registry.register(GetOutstandingInvoicesSummaryTool())
tool_registry.register(GetPayablesSummaryTool())
tool_registry.register(AnalyzeCashExposureTool())
tool_registry.register(ListFinanceAccountsTool())
tool_registry.register(ListFinancialPeriodsTool())
tool_registry.register(GetTrialBalanceTool())
