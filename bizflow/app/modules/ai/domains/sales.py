"""Sales specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Literal
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import SalesOrderStatus
from app.common.utils import utc_now
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.sales.service import SalesService

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 10
MAX_LIMIT = 50
SalesPeriod = Literal[
    "today",
    "this_week",
    "this_month",
    "this_quarter",
    "this_year",
    "last_30_days",
]


class SalesPerformanceSummaryInput(BaseModel):
    """Schema for tenant sales KPI summary inspection."""

    period: SalesPeriod = "this_month"

    model_config = ConfigDict(extra="forbid")


class SalesOrderListInput(BaseModel):
    """Schema for read-only sales order inspection."""

    status: SalesOrderStatus | None = None
    customer_id: UUID | None = None
    search: str | None = Field(None, min_length=1, max_length=255)
    period: SalesPeriod | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class SalesPerformanceAnalysisInput(BaseModel):
    """Schema for grounded sales performance investigation."""

    period: SalesPeriod = "this_month"
    status: SalesOrderStatus | None = None
    customer_id: UUID | None = None
    limit: int = Field(25, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")


class SalesOrderCreateInput(BaseModel):
    """Legacy schema for confirmed sales order creation."""

    customer_id: UUID
    items: list[dict[str, Any]] = Field(..., min_length=1)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid sales tool arguments: {exc}") from exc


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


def _decimal(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def _enum_value(value: Any) -> str | None:
    if value is None:
        return None
    return getattr(value, "value", str(value))


def _period_range(period: SalesPeriod) -> tuple[datetime, datetime]:
    now = utc_now()
    if period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "this_week":
        start = (now - timedelta(days=now.weekday())).replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )
    elif period == "this_month":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "this_quarter":
        quarter_month = ((now.month - 1) // 3) * 3 + 1
        start = now.replace(
            month=quarter_month,
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )
    elif period == "this_year":
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        start = now - timedelta(days=30)
    return start, now


def _customer_name(order: Any) -> str | None:
    customer = getattr(order, "customer", None)
    return getattr(customer, "display_name", None) or getattr(customer, "name", None)


def _order_summary(order: Any) -> dict[str, Any]:
    items = list(getattr(order, "items", []) or [])
    order_date = getattr(order, "order_date", None)
    return {
        "id": str(order.id),
        "organization_id": str(order.organization_id),
        "customer_id": str(order.customer_id),
        "customer_name": _customer_name(order),
        "order_number": getattr(order, "order_number", None),
        "status": _enum_value(getattr(order, "status", None)),
        "order_date": order_date.isoformat() if order_date else None,
        "currency": getattr(order, "currency", None),
        "subtotal": _decimal(getattr(order, "subtotal", None)),
        "tax_total": _decimal(getattr(order, "tax_total", None)),
        "discount_total": _decimal(getattr(order, "discount_total", None)),
        "total": _decimal(getattr(order, "total", None)),
        "paid_amount": _decimal(getattr(order, "paid_amount", None)),
        "balance_due": _decimal(getattr(order, "balance_due", None)),
        "item_count": len(items),
    }


def _status_breakdown(orders: list[Any]) -> list[dict[str, Any]]:
    by_status: dict[str, dict[str, Any]] = {}
    for order in orders:
        status = _enum_value(getattr(order, "status", None)) or "unknown"
        row = by_status.setdefault(status, {"status": status, "count": 0, "total": 0.0})
        row["count"] += 1
        row["total"] += _decimal(getattr(order, "total", None))
    return list(by_status.values())


def _top_products(orders: list[Any]) -> list[dict[str, Any]]:
    product_sales: dict[str, dict[str, Any]] = {}
    for order in orders:
        for item in list(getattr(order, "items", []) or []):
            product_id = str(getattr(item, "product_id", "unknown"))
            product = getattr(item, "product", None)
            row = product_sales.setdefault(
                product_id,
                {
                    "product_id": product_id,
                    "product_name": getattr(product, "name", None),
                    "quantity": 0,
                    "revenue": 0.0,
                },
            )
            row["quantity"] += int(getattr(item, "quantity", 0) or 0)
            row["revenue"] += _decimal(getattr(item, "total", None))
    return sorted(product_sales.values(), key=lambda item: item["revenue"], reverse=True)[:10]


def _sales_insights(orders: list[Any], total_orders: int) -> dict[str, Any]:
    total_value = sum(_decimal(getattr(order, "total", None)) for order in orders)
    average_order_value = total_value / len(orders) if orders else 0.0
    status_breakdown = _status_breakdown(orders)
    open_statuses = {
        SalesOrderStatus.DRAFT.value,
        SalesOrderStatus.PENDING.value,
        SalesOrderStatus.CONFIRMED.value,
        SalesOrderStatus.PROCESSING.value,
        SalesOrderStatus.PARTIALLY_SHIPPED.value,
    }
    open_orders = sum(
        1
        for order in orders
        if (_enum_value(getattr(order, "status", None)) or "") in open_statuses
    )
    limitations = []
    if total_orders > len(orders):
        limitations.append(
            "Analysis is based on the returned page of orders, not every matching order."
        )
    if not orders:
        limitations.append("No matching orders were returned for the requested filters.")

    return {
        "sampled_order_count": len(orders),
        "matching_order_count": total_orders,
        "sampled_total_value": round(total_value, 2),
        "sampled_average_order_value": round(average_order_value, 2),
        "open_order_count": open_orders,
        "status_breakdown": status_breakdown,
        "top_products": _top_products(orders),
        "grounding": {
            "source": "SalesService.get_orders",
            "limitations": limitations,
        },
    }


class GetSalesPerformanceSummaryTool(BaseBizFlowTool):
    """Retrieve summarized sales metrics for a specified timeframe."""

    name = "get_sales_performance_summary"
    description = (
        "Retrieves tenant sales order counts, completed revenue, and status totals."
    )
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "sales.order.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SalesPerformanceSummaryInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SalesPerformanceSummaryInput, arguments)
        metrics = await SalesService(db).get_order_summary(
            organization_id=ctx.organization_id
        )
        return {
            "period": params.period,
            "metrics": metrics,
            "grounding": {
                "source": "SalesService.get_order_summary",
                "limitations": [
                    "The current summary service returns all-time tenant totals; period is preserved for UI context."
                ],
            },
        }


class ListSalesOrdersTool(BaseBizFlowTool):
    """List tenant sales orders for investigation."""

    name = "list_sales_orders"
    description = "Lists tenant sales orders by status, customer, search term, and optional period."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "sales.order.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SalesOrderListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SalesOrderListInput, arguments)
        start_date, end_date = _period_range(params.period) if params.period else (None, None)
        orders, total = await SalesService(db).get_orders(
            organization_id=ctx.organization_id,
            limit=params.limit,
            offset=params.offset,
            status=params.status,
            customer_id=params.customer_id,
            start_date=start_date,
            end_date=end_date,
            search=params.search,
        )
        return {
            "total": total,
            "count": len(orders),
            "limit": params.limit,
            "offset": params.offset,
            "period": params.period,
            "orders": [_order_summary(order) for order in orders],
        }


class AnalyzeSalesPerformanceTool(BaseBizFlowTool):
    """Investigate sales performance using returned order data only."""

    name = "analyze_sales_performance"
    description = (
        "Analyzes tenant sales performance from matching orders and returns grounded "
        "status, value, and top-product observations."
    )
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "sales.order.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SalesPerformanceAnalysisInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SalesPerformanceAnalysisInput, arguments)
        start_date, end_date = _period_range(params.period)
        orders, total = await SalesService(db).get_orders(
            organization_id=ctx.organization_id,
            limit=params.limit,
            offset=0,
            status=params.status,
            customer_id=params.customer_id,
            start_date=start_date,
            end_date=end_date,
        )
        return {
            "period": params.period,
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "filters": {
                "status": params.status.value if params.status else None,
                "customer_id": str(params.customer_id) if params.customer_id else None,
            },
            "analysis": _sales_insights(orders, total),
        }


class CreateSalesOrderTool(BaseBizFlowTool):
    """Create a new customer order after explicit confirmation."""

    name = "create_sales_order"
    description = "Creates a new customer sales order with specified line items."
    category = ToolCategory.SALES
    risk_level = ToolRiskLevel.HIGH
    requires_confirmation = True
    required_permission = "sales.order.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(SalesOrderCreateInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(SalesOrderCreateInput, arguments)
        order = await SalesService(db).create_order(
            organization_id=ctx.organization_id,
            customer_id=params.customer_id,
            items=params.items,
            actor_id=ctx.user_id,
        )
        return {
            "order_id": str(order.id),
            "order_number": getattr(order, "order_number", "DRAFT"),
            "status": "created",
            "message": "Sales order generated successfully.",
        }


tool_registry.register(GetSalesPerformanceSummaryTool())
tool_registry.register(ListSalesOrdersTool())
tool_registry.register(AnalyzeSalesPerformanceTool())
tool_registry.register(CreateSalesOrderTool())
