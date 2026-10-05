"""Marketplace specialist tools for BizFlow AI."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 - Pydantic resolves this at runtime.

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.marketplace.service import MarketplaceService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 20
MAX_LIMIT = 100


class MarketplaceBusinessesInput(BaseModel):
    search: str | None = Field(None, max_length=120)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class MarketplaceProductsInput(BaseModel):
    organization_id: UUID | None = None
    category_id: UUID | None = None
    search: str | None = Field(None, max_length=120)
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


class MarketplaceOrdersInput(BaseModel):
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(0, ge=0)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid marketplace tool arguments: {exc}") from exc


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _decimal(value: Any) -> float:
    return float(value or 0)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _business_summary(business: Any) -> dict[str, Any]:
    return {
        "id": str(business.id),
        "name": getattr(business, "name", None),
        "slug": getattr(business, "slug", None),
        "status": _enum_value(getattr(business, "status", None)),
        "description": getattr(business, "description", None),
    }


def _product_summary(product: Any) -> dict[str, Any]:
    return {
        "id": str(product.id),
        "organization_id": _uuid(getattr(product, "organization_id", None)),
        "name": getattr(product, "name", None),
        "sku": getattr(product, "sku", None),
        "brand": getattr(product, "brand", None),
        "status": _enum_value(getattr(product, "status", None)),
        "base_price": _decimal(getattr(product, "base_price", None)),
        "currency": getattr(product, "currency", None),
        "is_track_inventory": getattr(product, "is_track_inventory", None),
    }


def _order_summary(order: Any) -> dict[str, Any]:
    return {
        "id": str(order.id),
        "organization_id": _uuid(getattr(order, "organization_id", None)),
        "order_number": getattr(order, "order_number", None),
        "status": _enum_value(getattr(order, "status", None)),
        "total": _decimal(getattr(order, "total", None)),
        "balance_due": _decimal(getattr(order, "balance_due", None)),
        "currency": getattr(order, "currency", None),
        "created_at": _iso(getattr(order, "created_at", None)),
    }


class ListMarketplaceBusinessesTool(BaseBizFlowTool):
    name = "list_marketplace_businesses"
    description = "Lists active marketplace businesses visible to customers."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = None

    def get_parameters_schema(self) -> dict[str, Any]:
        return MarketplaceBusinessesInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        del ctx
        params = _validate(MarketplaceBusinessesInput, arguments)
        businesses, total = await MarketplaceService(db).list_businesses(
            limit=params.limit,
            offset=params.offset,
            search=params.search,
        )
        return {
            "total_matching": total,
            "businesses": [_business_summary(item) for item in businesses],
            "grounding": {"source": "MarketplaceService.list_businesses"},
        }


class ListMarketplaceProductsTool(BaseBizFlowTool):
    name = "list_marketplace_products"
    description = "Lists active marketplace products visible to customers."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = None

    def get_parameters_schema(self) -> dict[str, Any]:
        return MarketplaceProductsInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        del ctx
        params = _validate(MarketplaceProductsInput, arguments)
        products, total = await MarketplaceService(db).list_products(
            limit=params.limit,
            offset=params.offset,
            organization_id=params.organization_id,
            search=params.search,
            category_id=params.category_id,
        )
        return {
            "total_matching": total,
            "products": [_product_summary(item) for item in products],
            "grounding": {"source": "MarketplaceService.list_products"},
        }


class ListMarketplaceCustomerOrdersTool(BaseBizFlowTool):
    name = "list_marketplace_customer_orders"
    description = "Lists current user's marketplace orders."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = None

    def get_parameters_schema(self) -> dict[str, Any]:
        return MarketplaceOrdersInput.model_json_schema()

    async def execute(self, db: AsyncSession, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        params = _validate(MarketplaceOrdersInput, arguments)
        orders, total = await MarketplaceService(db).list_customer_orders(
            user_id=ctx.user_id,
            limit=params.limit,
            offset=params.offset,
        )
        return {
            "total_matching": total,
            "orders": [_order_summary(item) for item in orders],
            "grounding": {"source": "MarketplaceService.list_customer_orders"},
        }


tool_registry.register(ListMarketplaceBusinessesTool())
tool_registry.register(ListMarketplaceProductsTool())
tool_registry.register(ListMarketplaceCustomerOrdersTool())
