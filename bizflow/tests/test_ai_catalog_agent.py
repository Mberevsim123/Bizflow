from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    ResourceNotFoundError,
    ValidationError,
)
from app.modules.ai.domains import catalog as catalog_tools
from app.modules.ai.enums import ToolExecutionStatus
from app.modules.ai.tools.base import ToolContext
from app.modules.ai.tools.executor import AIToolExecutor

EXPECTED_TAX_RATE = 7.5


class FakeCatalogService:
    def __init__(self, db) -> None:
        self.db = db
        self.search_calls = []

    async def search_products(self, **kwargs):
        self.search_calls.append(kwargs)
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                category_id=kwargs.get("category_id"),
                sku="ABC-123",
                name="Widget",
                slug="widget",
                status="active",
                product_type="physical",
                description=None,
                short_description=None,
                brand="Acme",
                unit="each",
                is_taxable=True,
                tax_rate=Decimal("7.5"),
                is_virtual=False,
                is_track_inventory=True,
                min_stock_level=1,
                max_stock_level=50,
                reorder_point=5,
            )
        ]

    async def get_product(self, product_id, organization_id):
        if str(product_id).endswith("0000"):
            raise ResourceNotFoundError("Product", str(product_id))
        return SimpleNamespace(
            id=product_id,
            organization_id=organization_id,
            category_id=None,
            sku="ABC-123",
            name="Widget",
            slug="widget",
            status="draft",
            product_type="physical",
            description="A useful widget",
            short_description=None,
            brand=None,
            unit="each",
            is_taxable=True,
            tax_rate=None,
            is_virtual=False,
            is_track_inventory=True,
            min_stock_level=None,
            max_stock_level=None,
            reorder_point=None,
        )

    async def list_categories(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                parent_id=kwargs.get("parent_id"),
                name="Hardware",
                slug="hardware",
                description=None,
                is_active=True,
                display_order=0,
            )
        ], 1

    async def get_category_tree(self, organization_id):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=organization_id,
                parent_id=None,
                name="Hardware",
                slug="hardware",
                description=None,
                is_active=True,
                display_order=0,
            )
        ]

    async def get_category(self, category_id, organization_id):
        return SimpleNamespace(
            id=category_id,
            organization_id=organization_id,
            parent_id=None,
            name="Hardware",
            slug="hardware",
            description=None,
            is_active=True,
            display_order=0,
        )

    async def create_product(self, **kwargs):
        if kwargs["sku"] == "DUPLICATE":
            raise ConflictError("Product with SKU 'DUPLICATE' already exists")
        return SimpleNamespace(
            id=uuid4(),
            organization_id=kwargs["organization_id"],
            category_id=kwargs.get("category_id"),
            sku=kwargs["sku"],
            name=kwargs["name"],
            slug=kwargs.get("slug") or kwargs["name"].lower(),
            status=kwargs.get("status", "draft"),
            product_type=kwargs.get("product_type", "physical"),
            description=kwargs.get("description"),
            short_description=kwargs.get("short_description"),
            brand=kwargs.get("brand"),
            unit=kwargs.get("unit"),
            is_taxable=kwargs.get("is_taxable", True),
            tax_rate=kwargs.get("tax_rate"),
            is_virtual=False,
            is_track_inventory=True,
            min_stock_level=kwargs.get("min_stock_level"),
            max_stock_level=kwargs.get("max_stock_level"),
            reorder_point=kwargs.get("reorder_point"),
        )


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-catalog-test",
    )


@pytest.fixture(autouse=True)
def fake_catalog_service(monkeypatch):
    monkeypatch.setattr(catalog_tools, "CatalogService", FakeCatalogService)


@pytest.mark.asyncio
async def test_search_catalog_products_validates_and_calls_service() -> None:
    result = await catalog_tools.SearchCatalogProductsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"query": "widget", "limit": 5},
    )

    assert result["count"] == 1
    assert result["products"][0]["sku"] == "ABC-123"
    assert result["products"][0]["tax_rate"] == EXPECTED_TAX_RATE


@pytest.mark.asyncio
async def test_get_catalog_product_propagates_cross_tenant_not_found() -> None:
    with pytest.raises(ResourceNotFoundError):
        await catalog_tools.GetCatalogProductTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"product_id": "00000000-0000-0000-0000-000000000000"},
        )


@pytest.mark.asyncio
async def test_list_catalog_categories_supports_tree_and_list_modes() -> None:
    list_result = await catalog_tools.ListCatalogCategoriesTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"tree": False},
    )
    tree_result = await catalog_tools.ListCatalogCategoriesTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"tree": True},
    )

    assert list_result["tree"] is False
    assert list_result["total"] == 1
    assert tree_result["tree"] is True
    assert tree_result["count"] == 1


@pytest.mark.asyncio
async def test_create_catalog_product_rejects_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid catalog tool arguments"):
        await catalog_tools.CreateCatalogProductTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"name": "Missing SKU"},
        )


@pytest.mark.asyncio
async def test_create_catalog_product_uses_service_and_propagates_duplicate_sku() -> None:
    created = await catalog_tools.CreateCatalogProductTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"sku": "NEW-1", "name": "New Product"},
    )
    assert created["status"] == "created"
    assert created["product"]["sku"] == "NEW-1"

    with pytest.raises(ConflictError, match="DUPLICATE"):
        await catalog_tools.CreateCatalogProductTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"sku": "DUPLICATE", "name": "Duplicate Product"},
        )


@pytest.mark.asyncio
async def test_prepare_catalog_product_update_requires_changes() -> None:
    with pytest.raises(ValidationError, match="At least one"):
        await catalog_tools.PrepareCatalogProductUpdateTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"product_id": str(uuid4())},
        )


@pytest.mark.asyncio
async def test_prepare_catalog_product_update_returns_review_plan() -> None:
    product_id = uuid4()
    result = await catalog_tools.PrepareCatalogProductUpdateTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"product_id": str(product_id), "name": "Renamed Widget"},
    )

    assert result["status"] == "prepared"
    assert result["product"]["id"] == str(product_id)
    assert result["proposed_changes"] == {"name": "Renamed Widget"}
    assert result["requires_execution_tool"] is True


@pytest.mark.asyncio
async def test_catalog_create_tool_permission_denial_stops_before_execution(monkeypatch) -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.added = []
            self.commits = 0

        def add(self, item) -> None:
            if getattr(item, "id", None) is None:
                item.id = uuid4()
            self.added.append(item)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            self.commits += 1

    class FakeAccessService:
        def __init__(self, db) -> None:
            self.db = db

        async def build_authorization_context(self, actor):
            del actor
            return object()

        async def require_permission(self, actor, permission_code, target_scope, context) -> None:
            del actor, permission_code, target_scope, context
            raise ForbiddenError("Denied")

    class FakeSecurityGateway:
        def __init__(self, db) -> None:
            self.db = db

        async def validate_tool_context(self, **kwargs) -> None:
            del kwargs

        async def validate_tool_allowed_by_control_policy(self, **kwargs) -> None:
            del kwargs

    monkeypatch.setattr("app.modules.ai.tools.executor.AccessService", FakeAccessService)
    monkeypatch.setattr("app.modules.ai.tools.executor.AISecurityGateway", FakeSecurityGateway)

    result = await AIToolExecutor(FakeSession()).execute_tool(
        ctx=_ctx(),
        tool_name="create_catalog_product",
        arguments={"sku": "NEW-1", "name": "New Product"},
    )

    assert result.status == ToolExecutionStatus.UNAUTHORIZED
    assert "catalog.product.create" in result.error
