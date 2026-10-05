"""Purchasing specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import datetime  # noqa: TC003 - Pydantic resolves this at runtime.
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import PurchaseOrderStatus, PurchaseOrderType, RequisitionStatus
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.purchasing.service import PurchasingService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 10
MAX_LIMIT = 50


class PurchaseOrderListInput(BaseModel):
    """Schema for purchase order inspection."""

    supplier_id: UUID | None = None
    status: PurchaseOrderStatus | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class PurchaseOrderGetInput(BaseModel):
    """Schema for purchase order detail inspection."""

    order_id: UUID

    model_config = ConfigDict(extra="forbid")


class PurchaseRequisitionListInput(BaseModel):
    """Schema for requisition inspection."""

    status: RequisitionStatus | None = None
    priority: str | None = Field(None, pattern="^(low|medium|high|urgent)$")
    requested_by: UUID | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class PurchaseOrderItemPlan(BaseModel):
    """Schema for one prepared purchase order line."""

    product_id: UUID
    variant_id: UUID | None = None
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    discount_value: Decimal | None = Field(None, ge=0)
    tax_rate: Decimal | None = Field(None, ge=0, le=100)
    notes: str | None = Field(None, max_length=500)
    metadata_: dict[str, Any] | None = None

    model_config = ConfigDict(extra="forbid")


class PurchaseOrderPrepareInput(BaseModel):
    """Schema for preparing a purchase order without saving it."""

    supplier_id: UUID
    items: list[PurchaseOrderItemPlan] = Field(..., min_length=1, max_length=50)
    order_type: PurchaseOrderType = PurchaseOrderType.STANDARD
    expected_delivery_date: datetime | None = None
    currency: str = Field("USD", min_length=3, max_length=3)
    payment_terms: str | None = Field(None, max_length=100)
    notes: str | None = Field(None, max_length=1000)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_unique_product_lines(self) -> PurchaseOrderPrepareInput:
        seen: set[tuple[UUID, UUID | None]] = set()
        for item in self.items:
            key = (item.product_id, item.variant_id)
            if key in seen:
                raise ValueError("Duplicate product and variant lines are not allowed")
            seen.add(key)
        return self


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid purchasing tool arguments: {exc}") from exc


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


def _purchase_item_summary(item: Any) -> dict[str, Any]:
    product = getattr(item, "product", None)
    return {
        "id": _uuid(getattr(item, "id", None)),
        "product_id": _uuid(getattr(item, "product_id", None)),
        "product_name": getattr(product, "name", None),
        "variant_id": _uuid(getattr(item, "variant_id", None)),
        "quantity": getattr(item, "quantity", None),
        "quantity_received": getattr(item, "quantity_received", None),
        "unit_price": _decimal(getattr(item, "unit_price", None)),
        "subtotal": _decimal(getattr(item, "subtotal", None)),
        "tax_amount": _decimal(getattr(item, "tax_amount", None)),
        "total": _decimal(getattr(item, "total", None)),
    }


def _purchase_order_summary(order: Any) -> dict[str, Any]:
    expected_delivery_date = getattr(order, "expected_delivery_date", None)
    return {
        "id": str(order.id),
        "organization_id": _uuid(getattr(order, "organization_id", None)),
        "order_number": getattr(order, "order_number", None),
        "supplier_id": _uuid(getattr(order, "supplier_id", None)),
        "supplier_name": getattr(getattr(order, "supplier", None), "company_name", None),
        "status": _enum_value(getattr(order, "status", None)),
        "order_type": _enum_value(getattr(order, "order_type", None)),
        "currency": getattr(order, "currency", None),
        "subtotal": _decimal(getattr(order, "subtotal", None)),
        "tax_total": _decimal(getattr(order, "tax_total", None)),
        "discount_total": _decimal(getattr(order, "discount_total", None)),
        "total": _decimal(getattr(order, "total", None)),
        "order_date": _iso(getattr(order, "order_date", None)),
        "expected_delivery_date": _iso(expected_delivery_date),
        "item_count": len(list(getattr(order, "items", []) or [])),
    }


def _purchase_order_detail(order: Any) -> dict[str, Any]:
    summary = _purchase_order_summary(order)
    summary["items"] = [
        _purchase_item_summary(item) for item in list(getattr(order, "items", []) or [])
    ]
    summary["notes"] = getattr(order, "notes", None)
    summary["payment_terms"] = getattr(order, "payment_terms", None)
    return summary


def _requisition_summary(requisition: Any) -> dict[str, Any]:
    return {
        "id": str(requisition.id),
        "organization_id": str(requisition.organization_id),
        "requisition_number": getattr(requisition, "requisition_number", None),
        "title": getattr(requisition, "title", None),
        "status": _enum_value(getattr(requisition, "status", None)),
        "priority": getattr(requisition, "priority", None),
        "department": getattr(requisition, "department", None),
        "requested_by": _uuid(getattr(requisition, "requested_by", None)),
        "required_date": _iso(getattr(requisition, "required_date", None)),
        "converted_order_id": _uuid(getattr(requisition, "converted_order_id", None)),
        "item_count": len(list(getattr(requisition, "items", []) or [])),
    }


def _line_amount(item: PurchaseOrderItemPlan) -> dict[str, float]:
    subtotal = item.quantity * item.unit_price
    discount = item.discount_value or Decimal(0)
    taxable = max(Decimal(0), subtotal - discount)
    tax = taxable * ((item.tax_rate or Decimal(0)) / Decimal(100))
    return {
        "subtotal": float(subtotal),
        "discount": float(discount),
        "tax": float(tax),
        "total": float(taxable + tax),
    }


class ListPurchaseOrdersTool(BaseBizFlowTool):
    """List tenant purchase orders for procurement analysis."""

    name = "list_purchase_orders"
    description = "Lists tenant purchase orders with optional supplier and status filters."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "purchasing.po.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PurchaseOrderListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(PurchaseOrderListInput, arguments)
        orders, total = await PurchasingService(db).get_orders(
            organization_id=ctx.organization_id,
            supplier_id=params.supplier_id,
            status=params.status,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total": total,
            "count": len(orders),
            "limit": params.limit,
            "offset": params.offset,
            "orders": [_purchase_order_summary(order) for order in orders],
            "grounding": {"source": "PurchasingService.get_orders"},
        }


class GetPurchaseOrderTool(BaseBizFlowTool):
    """Inspect a single purchase order."""

    name = "get_purchase_order"
    description = "Retrieves a tenant purchase order with line details."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "purchasing.po.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PurchaseOrderGetInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(PurchaseOrderGetInput, arguments)
        order = await PurchasingService(db).get_order_details(
            order_id=params.order_id,
            organization_id=ctx.organization_id,
        )
        return {
            "order": _purchase_order_detail(order),
            "grounding": {"source": "PurchasingService.get_order_details"},
        }


class ListPurchaseRequisitionsTool(BaseBizFlowTool):
    """List tenant purchase requisitions."""

    name = "list_purchase_requisitions"
    description = "Lists tenant purchase requisitions by status, priority, requester, and pagination."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "purchasing.requisition.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PurchaseRequisitionListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(PurchaseRequisitionListInput, arguments)
        requisitions, total = await PurchasingService(db).get_requisitions(
            organization_id=ctx.organization_id,
            status=params.status,
            priority=params.priority,
            requested_by=params.requested_by,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total": total,
            "count": len(requisitions),
            "limit": params.limit,
            "offset": params.offset,
            "requisitions": [
                _requisition_summary(requisition) for requisition in requisitions
            ],
            "grounding": {"source": "PurchasingService.get_requisitions"},
        }


class GetPurchaseSummaryTool(BaseBizFlowTool):
    """Retrieve grounded purchasing summary metrics."""

    name = "get_purchase_summary"
    description = "Returns tenant purchasing totals, pending approvals, overdue orders, and status breakdowns."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "purchasing.po.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return {"type": "object", "properties": {}, "additionalProperties": False}

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        _ = arguments
        summary = await PurchasingService(db).get_purchase_summary(
            organization_id=ctx.organization_id
        )
        return {
            "summary": summary,
            "grounding": {
                "source": "PurchasingService.get_purchase_summary",
                "limitations": [
                    "Summary uses purchasing service aggregates only.",
                    "Approval or send actions are not performed by this tool.",
                ],
            },
        }


class PreparePurchaseOrderTool(BaseBizFlowTool):
    """Prepare a purchase order payload without mutating data."""

    name = "prepare_purchase_order"
    description = "Validates a draft purchase order request without creating it."
    category = ToolCategory.PURCHASING
    risk_level = ToolRiskLevel.HIGH
    requires_confirmation = True
    required_permission = "purchasing.po.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(PurchaseOrderPrepareInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        del db
        params = _validate(PurchaseOrderPrepareInput, arguments)
        line_items = []
        totals = {"subtotal": 0.0, "discount": 0.0, "tax": 0.0, "total": 0.0}
        for item in params.items:
            amounts = _line_amount(item)
            for key, value in amounts.items():
                totals[key] += value
            line_items.append(
                {
                    **item.model_dump(mode="json", exclude_none=True),
                    **amounts,
                }
            )

        return {
            "prepared": True,
            "requires_confirmation": True,
            "operation": "purchasing.po.create",
            "organization_id": str(ctx.organization_id),
            "supplier_id": str(params.supplier_id),
            "order_type": params.order_type.value,
            "currency": params.currency.upper(),
            "expected_delivery_date": _iso(params.expected_delivery_date),
            "payment_terms": params.payment_terms,
            "notes": params.notes,
            "items": line_items,
            "estimated_totals": {key: round(value, 2) for key, value in totals.items()},
            "estimated_total": round(totals["total"], 2),
            "grounding": {
                "source": "PurchaseOrderPrepareInput validation",
                "limitations": [
                    "No purchase order has been created.",
                    "Supplier and product existence are enforced by PurchasingService during confirmed execution.",
                ],
            },
        }


tool_registry.register(ListPurchaseOrdersTool())
tool_registry.register(GetPurchaseOrderTool())
tool_registry.register(ListPurchaseRequisitionsTool())
tool_registry.register(GetPurchaseSummaryTool())
tool_registry.register(PreparePurchaseOrderTool())
