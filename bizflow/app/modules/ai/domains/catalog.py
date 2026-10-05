"""Catalog specialist tools for BizFlow AI."""
from __future__ import annotations

from decimal import Decimal  # noqa: TC003 - Pydantic resolves this at runtime.
from typing import TYPE_CHECKING, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic import ValidationError as PydanticValidationError

from app.common.enums import ProductStatus
from app.core.exceptions import ValidationError
from app.modules.ai.enums import ToolCategory, ToolRiskLevel
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import tool_registry
from app.modules.catalog.service import CatalogService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


DEFAULT_LIMIT = 10
MAX_LIMIT = 25


class CatalogSearchInput(BaseModel):
    """Schema for catalog product search."""

    query: str = Field(..., min_length=1, max_length=255)
    category_id: UUID | None = None
    limit: int = Field(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)

    model_config = ConfigDict(extra="forbid")


class CatalogProductGetInput(BaseModel):
    """Schema for product inspection."""

    product_id: UUID

    model_config = ConfigDict(extra="forbid")


class CatalogCategoryListInput(BaseModel):
    """Schema for category inspection."""

    parent_id: UUID | None = None
    include_inactive: bool = False
    tree: bool = False
    limit: int = Field(100, ge=1, le=200)

    model_config = ConfigDict(extra="forbid")


class CatalogProductCreateInput(BaseModel):
    """Schema for safe AI-driven product creation."""

    sku: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    slug: str | None = Field(None, min_length=1, max_length=255)
    category_id: UUID | None = None
    description: str | None = Field(None, max_length=5000)
    short_description: str | None = Field(None, max_length=500)
    product_type: str = Field("physical", max_length=30)
    brand: str | None = Field(None, max_length=120)
    status: ProductStatus = ProductStatus.DRAFT
    unit: str | None = Field(None, max_length=20)
    is_taxable: bool = True
    tax_rate: Decimal | None = Field(None, ge=0, le=100)
    min_stock_level: int | None = Field(None, ge=0)
    max_stock_level: int | None = Field(None, ge=0)
    reorder_point: int | None = Field(None, ge=0)
    metadata: dict[str, Any] | None = None

    model_config = ConfigDict(extra="forbid")


class CatalogProductUpdatePlanInput(BaseModel):
    """Schema for preparing product updates without mutating data."""

    product_id: UUID
    sku: str | None = Field(None, min_length=1, max_length=50)
    name: str | None = Field(None, min_length=1, max_length=255)
    slug: str | None = Field(None, min_length=1, max_length=255)
    category_id: UUID | None = None
    description: str | None = Field(None, max_length=5000)
    short_description: str | None = Field(None, max_length=500)
    status: ProductStatus | None = None
    unit: str | None = Field(None, max_length=20)
    min_stock_level: int | None = Field(None, ge=0)
    max_stock_level: int | None = Field(None, ge=0)
    reorder_point: int | None = Field(None, ge=0)

    model_config = ConfigDict(extra="forbid")


def _validate(schema: type[BaseModel], arguments: dict[str, Any]) -> BaseModel:
    try:
        return schema.model_validate(arguments)
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid catalog tool arguments: {exc}") from exc


def _uuid(value: Any) -> str | None:
    return str(value) if value else None


def _decimal(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _product_summary(product: Any) -> dict[str, Any]:
    return {
        "id": str(product.id),
        "organization_id": str(product.organization_id),
        "category_id": _uuid(getattr(product, "category_id", None)),
        "sku": getattr(product, "sku", None),
        "name": getattr(product, "name", None),
        "slug": getattr(product, "slug", None),
        "status": getattr(getattr(product, "status", None), "value", getattr(product, "status", None)),
        "product_type": getattr(product, "product_type", None),
        "description": getattr(product, "description", None),
        "short_description": getattr(product, "short_description", None),
        "brand": getattr(product, "brand", None),
        "unit": getattr(product, "unit", None),
        "is_taxable": getattr(product, "is_taxable", None),
        "tax_rate": _decimal(getattr(product, "tax_rate", None)),
        "is_virtual": getattr(product, "is_virtual", None),
        "is_track_inventory": getattr(product, "is_track_inventory", None),
        "min_stock_level": getattr(product, "min_stock_level", None),
        "max_stock_level": getattr(product, "max_stock_level", None),
        "reorder_point": getattr(product, "reorder_point", None),
    }


def _category_summary(category: Any) -> dict[str, Any]:
    return {
        "id": str(category.id),
        "organization_id": str(category.organization_id),
        "parent_id": _uuid(getattr(category, "parent_id", None)),
        "name": getattr(category, "name", None),
        "slug": getattr(category, "slug", None),
        "description": getattr(category, "description", None),
        "is_active": getattr(category, "is_active", None),
        "display_order": getattr(category, "display_order", None),
    }


def _model_schema(schema: type[BaseModel]) -> dict[str, Any]:
    return schema.model_json_schema()


class SearchCatalogProductsTool(BaseBizFlowTool):
    """Search and inspect items in the product catalog."""

    name = "search_catalog_products"
    description = "Search tenant catalog products by product name, SKU, or category filter."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "catalog.product.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CatalogSearchInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CatalogSearchInput, arguments)
        products = await CatalogService(db).search_products(
            organization_id=ctx.organization_id,
            query=params.query,
            limit=params.limit,
            category_id=params.category_id,
        )
        return {
            "count": len(products),
            "products": [_product_summary(product) for product in products],
        }


class GetCatalogProductTool(BaseBizFlowTool):
    """Inspect a single catalog product by ID."""

    name = "get_catalog_product"
    description = "Retrieves one tenant catalog product by ID."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "catalog.product.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CatalogProductGetInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CatalogProductGetInput, arguments)
        product = await CatalogService(db).get_product(
            product_id=params.product_id,
            organization_id=ctx.organization_id,
        )
        return {"product": _product_summary(product)}


class ListCatalogCategoriesTool(BaseBizFlowTool):
    """Inspect catalog categories."""

    name = "list_catalog_categories"
    description = "Lists tenant catalog categories or returns the category tree."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "catalog.category.read"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CatalogCategoryListInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CatalogCategoryListInput, arguments)
        service = CatalogService(db)
        if params.tree:
            categories = await service.get_category_tree(ctx.organization_id)
            return {
                "count": len(categories),
                "categories": [_category_summary(category) for category in categories],
                "tree": True,
            }

        categories, total = await service.list_categories(
            organization_id=ctx.organization_id,
            limit=params.limit,
            offset=0,
            include_inactive=params.include_inactive,
            parent_id=params.parent_id,
        )
        return {
            "count": len(categories),
            "total": total,
            "categories": [_category_summary(category) for category in categories],
            "tree": False,
        }


class CreateCatalogProductTool(BaseBizFlowTool):
    """Create a catalog product through CatalogService."""

    name = "create_catalog_product"
    description = "Creates a tenant catalog product after authorization and confirmation."
    category = ToolCategory.WRITE
    risk_level = ToolRiskLevel.MEDIUM
    requires_confirmation = True
    required_permission = "catalog.product.create"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CatalogProductCreateInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CatalogProductCreateInput, arguments)
        payload = params.model_dump(exclude={"sku", "name", "slug"}, exclude_none=True)
        product = await CatalogService(db).create_product(
            organization_id=ctx.organization_id,
            actor_id=ctx.user_id,
            sku=params.sku,
            name=params.name,
            slug=params.slug,
            **payload,
        )
        return {
            "status": "created",
            "product": _product_summary(product),
        }


class PrepareCatalogProductUpdateTool(BaseBizFlowTool):
    """Validate and prepare a product update without mutating catalog data."""

    name = "prepare_catalog_product_update"
    description = "Prepares a tenant catalog product update plan without executing the mutation."
    category = ToolCategory.READ
    risk_level = ToolRiskLevel.LOW
    requires_confirmation = False
    required_permission = "catalog.product.update"

    def get_parameters_schema(self) -> dict[str, Any]:
        return _model_schema(CatalogProductUpdatePlanInput)

    async def execute(
        self,
        db: AsyncSession,
        ctx: ToolContext,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        params = _validate(CatalogProductUpdatePlanInput, arguments)
        service = CatalogService(db)
        product = await service.get_product(
            product_id=params.product_id,
            organization_id=ctx.organization_id,
        )

        proposed_changes = params.model_dump(
            exclude={"product_id"},
            exclude_none=True,
            mode="json",
        )
        if not proposed_changes:
            raise ValidationError("At least one product field must be proposed for update.")

        category_id = proposed_changes.get("category_id")
        if category_id:
            await service.get_category(
                category_id=UUID(str(category_id)),
                organization_id=ctx.organization_id,
            )

        return {
            "status": "prepared",
            "product": _product_summary(product),
            "proposed_changes": proposed_changes,
            "requires_execution_tool": True,
            "message": "Review and approve this plan before executing a catalog product update.",
        }


tool_registry.register(SearchCatalogProductsTool())
tool_registry.register(GetCatalogProductTool())
tool_registry.register(ListCatalogCategoriesTool())
tool_registry.register(CreateCatalogProductTool())
tool_registry.register(PrepareCatalogProductUpdateTool())
