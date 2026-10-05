"""Billing specialist tools for BizFlow AI."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.billing.enums import (  # noqa: TC001
    InvoiceStatus,
    PaymentStatus,
    SubscriptionStatus,
)
from app.modules.billing.service import BillingService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 25
MAX_LIMIT = 100


class BillingListInput(BaseModel):
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class BillingPlansInput(BillingListInput):
    include_inactive: bool = False


class BillingSubscriptionsInput(BillingListInput):
    customer_id: UUID | None = None
    status: SubscriptionStatus | None = None


class BillingInvoicesInput(BillingListInput):
    customer_id: UUID | None = None
    subscription_id: UUID | None = None
    status: InvoiceStatus | None = None


class BillingPaymentsInput(BillingListInput):
    invoice_id: UUID | None = None
    status: PaymentStatus | None = None


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid billing tool arguments: {exc}") from exc


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _decimal(value: Any) -> float:
    return float(value or 0)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _plan_summary(plan: Any) -> dict[str, Any]:
    return {
        "id": str(plan.id),
        "name": getattr(plan, "name", None),
        "slug": getattr(plan, "slug", None),
        "price": _decimal(getattr(plan, "price", None)),
        "currency": getattr(plan, "currency", None),
        "billing_period": _enum_value(getattr(plan, "billing_period", None)),
        "is_active": getattr(plan, "is_active", None),
        "is_default": getattr(plan, "is_default", None),
    }


def _subscription_summary(subscription: Any) -> dict[str, Any]:
    return {
        "id": str(subscription.id),
        "customer_id": _uuid(getattr(subscription, "customer_id", None)),
        "plan_id": _uuid(getattr(subscription, "plan_id", None)),
        "status": _enum_value(getattr(subscription, "status", None)),
        "start_date": _iso(getattr(subscription, "start_date", None)),
        "end_date": _iso(getattr(subscription, "end_date", None)),
        "trial_end_date": _iso(getattr(subscription, "trial_end_date", None)),
    }


def _invoice_summary(invoice: Any) -> dict[str, Any]:
    return {
        "id": str(invoice.id),
        "invoice_number": getattr(invoice, "invoice_number", None),
        "customer_id": _uuid(getattr(invoice, "customer_id", None)),
        "subscription_id": _uuid(getattr(invoice, "subscription_id", None)),
        "status": _enum_value(getattr(invoice, "status", None)),
        "total": _decimal(getattr(invoice, "total", None)),
        "amount_paid": _decimal(getattr(invoice, "amount_paid", None)),
        "balance_due": _decimal(getattr(invoice, "balance_due", None)),
        "currency": getattr(invoice, "currency", None),
        "due_date": _iso(getattr(invoice, "due_date", None)),
    }


def _payment_summary(payment: Any) -> dict[str, Any]:
    return {
        "id": str(payment.id),
        "payment_number": getattr(payment, "payment_number", None),
        "invoice_id": _uuid(getattr(payment, "invoice_id", None)),
        "status": _enum_value(getattr(payment, "status", None)),
        "amount": _decimal(getattr(payment, "amount", None)),
        "currency": getattr(payment, "currency", None),
        "payment_method": _enum_value(getattr(payment, "payment_method", None)),
        "payment_date": _iso(getattr(payment, "payment_date", None)),
    }


class GetBillingSummaryTool(BaseBizFlowTool):
    name = "get_billing_summary"
    description = "Retrieves tenant billing summary metrics."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "billing.summary.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}, "additionalProperties": False}

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        _validate(BillingListInput, {**arguments, "limit": 1, "offset": 0})
        summary = await BillingService(db).get_summary(ctx.organization_id)
        return {"summary": summary, "grounding": {"source": "BillingService.get_summary"}}


class ListBillingPlansTool(BaseBizFlowTool):
    name = "list_billing_plans"
    description = "Lists subscription plans."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "billing.plan.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return BillingPlansInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(BillingPlansInput, arguments)
        plans, total = await BillingService(db).get_plans(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            include_inactive=params.include_inactive,
        )
        return {"total_matching": total, "plans": [_plan_summary(item) for item in plans], "grounding": {"source": "BillingService.get_plans"}}


class ListBillingSubscriptionsTool(BaseBizFlowTool):
    name = "list_billing_subscriptions"
    description = "Lists customer subscriptions."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "billing.subscription.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return BillingSubscriptionsInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(BillingSubscriptionsInput, arguments)
        subscriptions, total = await BillingService(db).get_subscriptions(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            customer_id=params.customer_id,
            status=params.status,
        )
        return {"total_matching": total, "subscriptions": [_subscription_summary(item) for item in subscriptions], "grounding": {"source": "BillingService.get_subscriptions"}}


class ListBillingInvoicesTool(BaseBizFlowTool):
    name = "list_billing_invoices"
    description = "Lists billing invoices."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "billing.invoice.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return BillingInvoicesInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(BillingInvoicesInput, arguments)
        invoices, total = await BillingService(db).get_invoices(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            customer_id=params.customer_id,
            subscription_id=params.subscription_id,
            status=params.status,
        )
        return {"total_matching": total, "invoices": [_invoice_summary(item) for item in invoices], "grounding": {"source": "BillingService.get_invoices"}}


class ListBillingPaymentsTool(BaseBizFlowTool):
    name = "list_billing_payments"
    description = "Lists billing payments."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "billing.payment.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return BillingPaymentsInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(BillingPaymentsInput, arguments)
        payments, total = await BillingService(db).get_payments(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            invoice_id=params.invoice_id,
            status=params.status,
        )
        return {"total_matching": total, "payments": [_payment_summary(item) for item in payments], "grounding": {"source": "BillingService.get_payments"}}


tool_registry.register(GetBillingSummaryTool())
tool_registry.register(ListBillingPlansTool())
tool_registry.register(ListBillingSubscriptionsTool())
tool_registry.register(ListBillingInvoicesTool())
tool_registry.register(ListBillingPaymentsTool())
