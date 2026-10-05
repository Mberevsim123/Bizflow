"""Inventory specialist tools for BizFlow AI."""
from __future__ import annotations

from datetime import datetime  # noqa: TC003 - Pydantic resolves this at runtime.
from decimal import Decimal  # noqa: TC003 - Pydantic resolves this at runtime.
from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)
from pydantic import (
    ValidationError as PydanticValidationError,
)

from app.common.enums import (
    InventoryMovementType,  # noqa: TC001 - Pydantic resolves this at runtime.
)
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.inventory.service import InventoryService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 25
MAX_LIMIT = 100


class InventoryStockInput(BaseModel):
    """Schema for stock inspection."""

    only_low_stock: bool = False
    search: str | None = Field(None, max_length=255)
    warehouse_id: UUID | None = None
    product_id: UUID | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")


class InventoryMovementHistoryInput(BaseModel):
    """Schema for movement history inspection."""

    warehouse_id: UUID | None = None
    movement_type: str | None = Field(None, max_length=50)
    status: str | None = Field(None, max_length=50)
    start_date: datetime | None = None
    end_date: datetime | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")


class InventoryReservationListInput(BaseModel):
    """Schema for reservation inspection."""

    status: str | None = Field(None, max_length=50)
    warehouse_id: UUID | None = None
    product_id: UUID | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")


class InventoryMovementItemPlan(BaseModel):
    """Schema for one prepared inventory movement item."""

    product_id: UUID
    variant_id: UUID | None = None
    quantity: int = Field(..., gt=0)
    unit_cost: Decimal | None = Field(None, ge=0)
    metadata: dict[str, Any] | None = None

    model_config = ConfigDict(extra="forbid")


class InventoryMovementPrepareInput(BaseModel):
    """Schema for preparing a movement without mutating stock."""

    warehouse_id: UUID
    movement_type: InventoryMovementType
    items: list[InventoryMovementItemPlan] = Field(..., min_length=1, max_length=50)
    description: str | None = Field(None, max_length=1000)
    reference_type: str | None = Field(None, max_length=50)
    reference_id: UUID | None = None

    model_config = ConfigDict(extra="forbid")


class InventoryTransferItemPlan(BaseModel):
    """Schema for one prepared stock transfer item."""

    product_id: UUID
    variant_id: UUID | None = None
    quantity_requested: int = Field(..., gt=0)
    unit_cost: Decimal | None = Field(None, ge=0)
    metadata: dict[str, Any] | None = None

    model_config = ConfigDict(extra="forbid")


class InventoryTransferPrepareInput(BaseModel):
    """Schema for preparing a transfer without mutating stock."""

    source_warehouse_id: UUID
    destination_warehouse_id: UUID
    items: list[InventoryTransferItemPlan] = Field(..., min_length=1, max_length=50)
    description: str | None = Field(None, max_length=1000)
    expected_delivery_date: datetime | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_distinct_warehouses(self) -> InventoryTransferPrepareInput:
        if self.source_warehouse_id == self.destination_warehouse_id:
            raise ValueError("Source and destination warehouses must be different")
        return self


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid inventory tool arguments: {exc}") from exc


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _decimal(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _stock_balance_summary(item: Any) -> dict[str, Any]:
    available = getattr(item, "quantity_available", 0)
    reorder_point = getattr(item, "reorder_point", None)
    max_stock = getattr(item, "max_stock_level", None)
    recommended_reorder_quantity = 0
    if reorder_point is not None and available <= reorder_point:
        target = max_stock or (reorder_point * 2)
        recommended_reorder_quantity = max(0, target - available)

    return {
        "balance_id": _uuid(getattr(item, "id", None)),
        "warehouse_id": str(item.warehouse_id),
        "product_id": str(item.product_id),
        "variant_id": _uuid(getattr(item, "variant_id", None)),
        "product_name": getattr(item, "product_name", None),
        "product_sku": getattr(item, "product_sku", None),
        "warehouse_name": getattr(item, "warehouse_name", None),
        "available_quantity": available,
        "on_hand_quantity": getattr(item, "quantity_on_hand", None),
        "reserved_quantity": getattr(item, "quantity_reserved", None),
        "ordered_quantity": getattr(item, "quantity_ordered", None),
        "reorder_threshold": reorder_point,
        "max_stock_level": max_stock,
        "safety_stock": getattr(item, "safety_stock", None),
        "is_low_stock": reorder_point is not None and available <= reorder_point,
        "is_out_of_stock": available <= 0,
        "recommended_reorder_quantity": recommended_reorder_quantity,
    }


def _movement_summary(item: Any) -> dict[str, Any]:
    return {
        "id": str(item.id),
        "warehouse_id": str(item.warehouse_id),
        "movement_type": _enum_value(getattr(item, "movement_type", None)),
        "status": _enum_value(getattr(item, "status", None)),
        "description": getattr(item, "description", None),
        "reference_type": getattr(item, "reference_type", None),
        "reference_id": _uuid(getattr(item, "reference_id", None)),
        "movement_date": getattr(item, "movement_date", None).isoformat()
        if getattr(item, "movement_date", None)
        else None,
        "created_by": _uuid(getattr(item, "created_by", None)),
    }


def _reservation_summary(item: Any) -> dict[str, Any]:
    quantity = getattr(item, "quantity", 0)
    fulfilled = getattr(item, "quantity_fulfilled", 0)
    return {
        "id": str(item.id),
        "warehouse_id": str(item.warehouse_id),
        "product_id": str(item.product_id),
        "variant_id": _uuid(getattr(item, "variant_id", None)),
        "reference_type": getattr(item, "reference_type", None),
        "reference_id": _uuid(getattr(item, "reference_id", None)),
        "quantity": quantity,
        "quantity_fulfilled": fulfilled,
        "remaining_quantity": max(0, quantity - fulfilled),
        "status": _enum_value(getattr(item, "status", None)),
        "expires_at": getattr(item, "expires_at", None).isoformat()
        if getattr(item, "expires_at", None)
        else None,
    }


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


class CheckStockLevelsTool(BaseBizFlowTool):
    """Check stock levels or list items below reorder threshold."""

    name = "check_inventory_stock"
    description = "Retrieves stock balances with optional warehouse, product, search, and low-stock filters."
    category = ToolCategory.INVENTORY
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "inventory.stock.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryStockInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryStockInput, arguments)
        items, total = await InventoryService(db).get_stock_balances(
            organization_id=ctx.organization_id,
            warehouse_id=params.warehouse_id,
            product_id=params.product_id,
            search=params.search,
            low_stock_only=params.only_low_stock,
            limit=params.limit,
        )
        summaries = [_stock_balance_summary(item) for item in items]
        return {
            "total_items": total,
            "returned_items": len(summaries),
            "low_stock_count": sum(1 for item in summaries if item["is_low_stock"]),
            "out_of_stock_count": sum(1 for item in summaries if item["is_out_of_stock"]),
            "items": summaries,
        }


class AnalyzeLowStockTool(BaseBizFlowTool):
    """Analyze low-stock balances and recommend replenishment quantities."""

    name = "analyze_inventory_low_stock"
    description = "Analyzes low-stock inventory and returns replenishment recommendations."
    category = ToolCategory.ANALYTICS
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "inventory.stock.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryStockInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryStockInput, {**arguments, "only_low_stock": True})
        items, total = await InventoryService(db).get_stock_balances(
            organization_id=ctx.organization_id,
            warehouse_id=params.warehouse_id,
            product_id=params.product_id,
            search=params.search,
            low_stock_only=True,
            limit=params.limit,
        )
        summaries = [_stock_balance_summary(item) for item in items]
        total_reorder = sum(item["recommended_reorder_quantity"] for item in summaries)
        return {
            "total_low_stock_items": total,
            "returned_items": len(summaries),
            "out_of_stock_count": sum(1 for item in summaries if item["is_out_of_stock"]),
            "total_recommended_reorder_quantity": total_reorder,
            "recommendations": summaries,
        }


class ListInventoryMovementsTool(BaseBizFlowTool):
    """Inspect inventory movement history."""

    name = "list_inventory_movements"
    description = "Lists inventory movement history for investigation and audit."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "inventory.movement.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryMovementHistoryInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryMovementHistoryInput, arguments)
        items, total = await InventoryService(db).get_movements(
            organization_id=ctx.organization_id,
            limit=params.limit,
            warehouse_id=params.warehouse_id,
            movement_type=params.movement_type,
            status=params.status,
            start_date=params.start_date,
            end_date=params.end_date,
        )
        return {
            "total_items": total,
            "movements": [_movement_summary(item) for item in items],
        }


class ListInventoryReservationsTool(BaseBizFlowTool):
    """Inspect stock reservations."""

    name = "list_inventory_reservations"
    description = "Lists stock reservations to explain committed or unavailable stock."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "inventory.reservation.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryReservationListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryReservationListInput, arguments)
        items, total = await InventoryService(db).get_reservations(
            organization_id=ctx.organization_id,
            limit=params.limit,
            status=params.status,
            warehouse_id=params.warehouse_id,
            product_id=params.product_id,
        )
        return {
            "total_items": total,
            "reservations": [_reservation_summary(item) for item in items],
        }


class PrepareInventoryMovementTool(BaseBizFlowTool):
    """Prepare a movement plan without mutating stock."""

    name = "prepare_inventory_movement"
    description = "Prepares an inventory movement plan for human review without changing stock."
    category = ToolCategory.INVENTORY
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = True
    required_permission = "inventory.movement.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryMovementPrepareInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryMovementPrepareInput, arguments)
        service = InventoryService(db)
        await service._validate_warehouse(ctx.organization_id, params.warehouse_id)  # noqa: SLF001
        for item in params.items:
            await service._validate_product_variant(  # noqa: SLF001
                ctx.organization_id,
                item.product_id,
                item.variant_id,
            )

        return {
            "status": "prepared",
            "requires_execution_tool": True,
            "requires_human_approval": True,
            "movement_plan": params.model_dump(mode="json"),
            "message": "Review and approve this movement plan before executing inventory mutation.",
        }


class PrepareInventoryTransferTool(BaseBizFlowTool):
    """Prepare a stock transfer plan without mutating stock."""

    name = "prepare_inventory_transfer"
    description = "Prepares a stock transfer plan for human review without changing stock."
    category = ToolCategory.INVENTORY
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = True
    required_permission = "inventory.transfer.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(InventoryTransferPrepareInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(InventoryTransferPrepareInput, arguments)
        service = InventoryService(db)
        await service._validate_warehouse(ctx.organization_id, params.source_warehouse_id)  # noqa: SLF001
        await service._validate_warehouse(ctx.organization_id, params.destination_warehouse_id)  # noqa: SLF001
        for item in params.items:
            await service._validate_product_variant(  # noqa: SLF001
                ctx.organization_id,
                item.product_id,
                item.variant_id,
            )

        return {
            "status": "prepared",
            "requires_execution_tool": True,
            "requires_human_approval": True,
            "transfer_plan": params.model_dump(mode="json"),
            "message": "Review and approve this transfer plan before executing inventory mutation.",
        }


tool_registry.register(CheckStockLevelsTool())
tool_registry.register(AnalyzeLowStockTool())
tool_registry.register(ListInventoryMovementsTool())
tool_registry.register(ListInventoryReservationsTool())
tool_registry.register(PrepareInventoryMovementTool())
tool_registry.register(PrepareInventoryTransferTool())
