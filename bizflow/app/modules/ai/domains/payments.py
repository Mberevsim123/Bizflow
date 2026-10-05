"""Payments specialist tools for BizFlow AI."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.payments.enums import PaymentPurpose, PaymentStatus  # noqa: TC001
from app.modules.payments.service import PaymentService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 25
MAX_LIMIT = 100


class PaymentTransactionsInput(BaseModel):
    status: PaymentStatus | None = None
    purpose: PaymentPurpose | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class PaymentListInput(BaseModel):
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid payments tool arguments: {exc}") from exc


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _decimal(value: Any) -> float:
    return float(value or 0)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _transaction_summary(transaction: Any) -> dict[str, Any]:
    return {
        "id": str(transaction.id),
        "organization_id": _uuid(getattr(transaction, "organization_id", None)),
        "internal_reference": getattr(transaction, "internal_reference", None),
        "provider": _enum_value(getattr(transaction, "provider", None)),
        "provider_reference": getattr(transaction, "provider_reference", None),
        "status": _enum_value(getattr(transaction, "status", None)),
        "payment_purpose": _enum_value(getattr(transaction, "payment_purpose", None)),
        "payment_method": _enum_value(getattr(transaction, "payment_method", None)),
        "amount": _decimal(getattr(transaction, "amount", None)),
        "currency": getattr(transaction, "currency", None),
        "order_id": _uuid(getattr(transaction, "order_id", None)),
        "subscription_id": _uuid(getattr(transaction, "subscription_id", None)),
        "billing_invoice_id": _uuid(getattr(transaction, "billing_invoice_id", None)),
        "created_at": _iso(getattr(transaction, "created_at", None)),
        "paid_at": _iso(getattr(transaction, "paid_at", None)),
    }


def _refund_summary(refund: Any) -> dict[str, Any]:
    return {
        "id": str(refund.id),
        "transaction_id": _uuid(getattr(refund, "transaction_id", None)),
        "provider": _enum_value(getattr(refund, "provider", None)),
        "refund_reference": getattr(refund, "refund_reference", None),
        "status": _enum_value(getattr(refund, "status", None)),
        "amount": _decimal(getattr(refund, "amount", None)),
        "currency": getattr(refund, "currency", None),
        "reason": getattr(refund, "reason", None),
        "created_at": _iso(getattr(refund, "created_at", None)),
    }


def _reconciliation_summary(run: Any) -> dict[str, Any]:
    return {
        "id": str(run.id),
        "provider": _enum_value(getattr(run, "provider", None)),
        "status": _enum_value(getattr(run, "status", None)),
        "checked_count": getattr(run, "checked_count", None),
        "updated_count": getattr(run, "updated_count", None),
        "failed_count": getattr(run, "failed_count", None),
        "created_at": _iso(getattr(run, "created_at", None)),
        "completed_at": _iso(getattr(run, "completed_at", None)),
    }


def _config_summary(config: Any) -> dict[str, Any]:
    return {
        "id": str(config.id),
        "provider": _enum_value(getattr(config, "provider", None)),
        "currency": getattr(config, "currency", None),
        "enabled_payment_methods": getattr(config, "enabled_payment_methods", None) or [],
        "settlement_status": getattr(config, "settlement_status", None),
        "verification_status": getattr(config, "verification_status", None),
        "is_active": getattr(config, "is_active", None),
        "has_subaccount": bool(getattr(config, "subaccount_id", None)),
    }


class ListPaymentTransactionsTool(BaseBizFlowTool):
    name = "list_payment_transactions"
    description = "Lists tenant external payment transactions with status and purpose filters."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "payments.transaction.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return PaymentTransactionsInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(PaymentTransactionsInput, arguments)
        transactions, total = await PaymentService(db).list_transactions(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            status=params.status,
            purpose=params.purpose,
        )
        return {
            "total_matching": total,
            "returned_items": len(transactions),
            "transactions": [_transaction_summary(item) for item in transactions],
            "grounding": {"source": "PaymentService.list_transactions"},
        }


class ListPaymentRefundsTool(BaseBizFlowTool):
    name = "list_payment_refunds"
    description = "Lists tenant payment refunds."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "payments.transaction.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return PaymentListInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(PaymentListInput, arguments)
        refunds, total = await PaymentService(db).list_refunds(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total_matching": total,
            "returned_items": len(refunds),
            "refunds": [_refund_summary(item) for item in refunds],
            "grounding": {"source": "PaymentService.list_refunds"},
        }


class ListPaymentReconciliationRunsTool(BaseBizFlowTool):
    name = "list_payment_reconciliation_runs"
    description = "Lists payment reconciliation run history."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "payments.reconciliation.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return PaymentListInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(PaymentListInput, arguments)
        runs, total = await PaymentService(db).list_reconciliation_runs(
            ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total_matching": total,
            "returned_items": len(runs),
            "reconciliation_runs": [_reconciliation_summary(item) for item in runs],
            "grounding": {"source": "PaymentService.list_reconciliation_runs"},
        }


class ListPaymentProviderConfigsTool(BaseBizFlowTool):
    name = "list_payment_provider_configs"
    description = "Lists non-secret tenant payment provider configuration status."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "payments.config.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}, "additionalProperties": False}

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        _validate(PaymentListInput, {**arguments, "limit": 1, "offset": 0})
        configs = await PaymentService(db).list_organization_configs(ctx.organization_id)
        return {
            "count": len(configs),
            "configs": [_config_summary(item) for item in configs],
            "grounding": {
                "source": "PaymentService.list_organization_configs",
                "limitations": ["Secret provider configuration values are never returned."],
            },
        }


tool_registry.register(ListPaymentTransactionsTool())
tool_registry.register(ListPaymentRefundsTool())
tool_registry.register(ListPaymentReconciliationRunsTool())
tool_registry.register(ListPaymentProviderConfigsTool())
