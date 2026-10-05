from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ForbiddenError, ResourceNotFoundError, ValidationError
from app.modules.ai.domains import inventory as inventory_tools
from app.modules.ai.enums import ToolExecutionStatus
from app.modules.ai.models import AIApproval
from app.modules.ai.tools.base import ToolContext
from app.modules.ai.tools.executor import AIToolExecutor

EXPECTED_REORDER_QUANTITY = 18
EXPECTED_REMAINING_RESERVATION = 3


class FakeInventoryService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_stock_balances(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                warehouse_id=kwargs.get("warehouse_id") or uuid4(),
                product_id=kwargs.get("product_id") or uuid4(),
                variant_id=None,
                product_name="Widget",
                product_sku="WID-1",
                warehouse_name="Main",
                quantity_available=2 if kwargs.get("low_stock_only") else 12,
                quantity_on_hand=15,
                quantity_reserved=3,
                quantity_ordered=0,
                reorder_point=5,
                max_stock_level=20,
                safety_stock=2,
            )
        ], 1

    async def get_movements(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                warehouse_id=kwargs.get("warehouse_id") or uuid4(),
                movement_type="inbound",
                status="completed",
                description="Restock",
                reference_type=None,
                reference_id=None,
                movement_date=datetime.now(UTC),
                created_by=uuid4(),
            )
        ], 1

    async def get_reservations(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                warehouse_id=kwargs.get("warehouse_id") or uuid4(),
                product_id=kwargs.get("product_id") or uuid4(),
                variant_id=None,
                reference_type="sales_order",
                reference_id=uuid4(),
                quantity=5,
                quantity_fulfilled=2,
                status="confirmed",
                expires_at=datetime.now(UTC),
            )
        ], 1

    async def _validate_warehouse(self, organization_id, warehouse_id):
        del organization_id
        if str(warehouse_id).endswith("0000"):
            raise ResourceNotFoundError("Warehouse", str(warehouse_id))

    async def _validate_product_variant(self, organization_id, product_id, variant_id):
        del organization_id, variant_id
        if str(product_id).endswith("0000"):
            raise ResourceNotFoundError("Product", str(product_id))


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-inventory-test",
    )


@pytest.fixture(autouse=True)
def fake_inventory_service(monkeypatch):
    monkeypatch.setattr(inventory_tools, "InventoryService", FakeInventoryService)


@pytest.mark.asyncio
async def test_check_inventory_stock_returns_summaries_and_flags() -> None:
    result = await inventory_tools.CheckStockLevelsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"search": "widget", "limit": 10},
    )

    assert result["total_items"] == 1
    assert result["items"][0]["product_sku"] == "WID-1"
    assert result["items"][0]["is_low_stock"] is False
    assert result["items"][0]["recommended_reorder_quantity"] == 0


@pytest.mark.asyncio
async def test_analyze_inventory_low_stock_recommends_replenishment() -> None:
    result = await inventory_tools.AnalyzeLowStockTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"limit": 10},
    )

    assert result["total_low_stock_items"] == 1
    assert result["recommendations"][0]["is_low_stock"] is True
    assert result["total_recommended_reorder_quantity"] == EXPECTED_REORDER_QUANTITY


@pytest.mark.asyncio
async def test_inventory_history_tools_read_movements_and_reservations() -> None:
    movement_result = await inventory_tools.ListInventoryMovementsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "completed"},
    )
    reservation_result = await inventory_tools.ListInventoryReservationsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "confirmed"},
    )

    assert movement_result["total_items"] == 1
    assert movement_result["movements"][0]["movement_type"] == "inbound"
    assert reservation_result["total_items"] == 1
    assert (
        reservation_result["reservations"][0]["remaining_quantity"]
        == EXPECTED_REMAINING_RESERVATION
    )


@pytest.mark.asyncio
async def test_prepare_inventory_movement_validates_without_mutating() -> None:
    warehouse_id = uuid4()
    product_id = uuid4()

    result = await inventory_tools.PrepareInventoryMovementTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={
            "warehouse_id": str(warehouse_id),
            "movement_type": "inbound",
            "items": [{"product_id": str(product_id), "quantity": 4}],
            "description": "Restock plan",
        },
    )

    assert result["status"] == "prepared"
    assert result["requires_human_approval"] is True
    assert result["movement_plan"]["warehouse_id"] == str(warehouse_id)


@pytest.mark.asyncio
async def test_prepare_inventory_transfer_rejects_same_warehouse() -> None:
    warehouse_id = uuid4()
    product_id = uuid4()

    with pytest.raises(ValidationError, match="Invalid inventory tool arguments"):
        await inventory_tools.PrepareInventoryTransferTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={
                "source_warehouse_id": str(warehouse_id),
                "destination_warehouse_id": str(warehouse_id),
                "items": [{"product_id": str(product_id), "quantity_requested": 2}],
            },
        )


@pytest.mark.asyncio
async def test_prepare_inventory_transfer_propagates_cross_tenant_resource_errors() -> None:
    bad_warehouse_id = "00000000-0000-0000-0000-000000000000"
    product_id = uuid4()

    with pytest.raises(ResourceNotFoundError, match="Warehouse"):
        await inventory_tools.PrepareInventoryTransferTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={
                "source_warehouse_id": bad_warehouse_id,
                "destination_warehouse_id": str(uuid4()),
                "items": [{"product_id": str(product_id), "quantity_requested": 2}],
            },
        )


@pytest.mark.asyncio
async def test_prepare_inventory_movement_requires_confirmation_in_executor(monkeypatch) -> None:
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

        async def scalar(self, stmt):
            del stmt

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

    class FakeSecurityGateway:
        def __init__(self, db) -> None:
            self.db = db

        async def validate_tool_context(self, **kwargs) -> None:
            del kwargs

        async def validate_tool_allowed_by_control_policy(self, **kwargs) -> None:
            del kwargs

    monkeypatch.setattr("app.modules.ai.tools.executor.AccessService", FakeAccessService)
    monkeypatch.setattr("app.modules.ai.tools.executor.AISecurityGateway", FakeSecurityGateway)

    fake_session = FakeSession()
    result = await AIToolExecutor(fake_session).execute_tool(
        ctx=_ctx(),
        tool_name="prepare_inventory_movement",
        arguments={
            "warehouse_id": str(uuid4()),
            "movement_type": "inbound",
            "items": [{"product_id": str(uuid4()), "quantity": 1}],
        },
    )

    assert result.status == ToolExecutionStatus.CONFIRMATION_REQUIRED
    assert result.requires_user_confirmation is True
    assert any(isinstance(item, AIApproval) for item in fake_session.added)
    assert result.result is not None
    assert "approval_id" in result.result


@pytest.mark.asyncio
async def test_inventory_tool_permission_denial_stops_before_execution(monkeypatch) -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.added = []

        def add(self, item) -> None:
            if getattr(item, "id", None) is None:
                item.id = uuid4()
            self.added.append(item)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            return None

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
        tool_name="prepare_inventory_transfer",
        arguments={
            "source_warehouse_id": str(uuid4()),
            "destination_warehouse_id": str(uuid4()),
            "items": [{"product_id": str(uuid4()), "quantity_requested": 1}],
        },
    )

    assert result.status == ToolExecutionStatus.UNAUTHORIZED
    assert "inventory.transfer.create" in result.error
