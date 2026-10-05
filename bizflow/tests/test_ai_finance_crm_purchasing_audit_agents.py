from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.common.enums import PaymentStatus, PurchaseOrderStatus
from app.core.exceptions import ValidationError
from app.modules.ai.domains import audit as audit_tools
from app.modules.ai.domains import crm as crm_tools
from app.modules.ai.domains import finance as finance_tools
from app.modules.ai.domains import purchasing as purchasing_tools
from app.modules.ai.tools.base import ToolContext
from app.modules.audit.enums import AuditAction, AuditEntityType


class FakeFinanceService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_receivables(self, **kwargs):
        item = SimpleNamespace(
            id=uuid4(),
            reference_number="INV-1",
            customer_id=uuid4(),
            status=kwargs.get("status") or PaymentStatus.PENDING,
            amount=Decimal("150.00"),
            balance=Decimal("75.50"),
            due_date=datetime(2026, 1, 31, tzinfo=UTC),
        )
        return [item], 1

    async def get_overdue_receivables(self, organization_id):
        del organization_id
        return [
            SimpleNamespace(
                id=uuid4(),
                reference_number="INV-2",
                customer_id=uuid4(),
                status=PaymentStatus.OVERDUE,
                amount=Decimal("80.00"),
                balance=Decimal("80.00"),
                due_date=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ]


class FakeCRMService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_customers(self, **kwargs):
        customer = SimpleNamespace(
            id=uuid4(),
            display_name="Acme Corp",
            email="buyer@example.com",
            phone="+15551234567",
            company_name="Acme Corp",
            status="active",
        )
        return [customer], 1


class FakePurchasingService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_orders(self, **kwargs):
        order = SimpleNamespace(
            id=uuid4(),
            order_number="PO-1",
            supplier_id=kwargs.get("supplier_id") or uuid4(),
            supplier=SimpleNamespace(company_name="Supply Co"),
            status=kwargs.get("status") or PurchaseOrderStatus.DRAFT,
            currency="USD",
            subtotal=Decimal("100.00"),
            tax_total=Decimal("7.50"),
            total=Decimal("107.50"),
            expected_delivery_date=datetime(2026, 2, 1, tzinfo=UTC),
        )
        return [order], 1


class FakeAuditService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_audit_logs(self, **kwargs):
        log = SimpleNamespace(
            id=uuid4(),
            action=kwargs.get("action") or AuditAction.UPDATE,
            entity_type=kwargs.get("entity_type") or AuditEntityType.USER,
            entity_id=uuid4(),
            user_id=kwargs.get("target_user_id") or uuid4(),
            created_at=datetime(2026, 1, 15, tzinfo=UTC),
            ip_address="203.0.113.10",
        )
        return [log]


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-remaining-agent-test",
    )


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    monkeypatch.setattr(finance_tools, "FinanceService", FakeFinanceService)
    monkeypatch.setattr(crm_tools, "CRMService", FakeCRMService)
    monkeypatch.setattr(purchasing_tools, "PurchasingService", FakePurchasingService)
    monkeypatch.setattr(audit_tools, "AuditService", FakeAuditService)


@pytest.mark.asyncio
async def test_finance_tool_returns_grounded_receivables_summary() -> None:
    result = await finance_tools.GetOutstandingInvoicesSummaryTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "all", "limit": 10},
    )

    assert result["summary"]["total_matching"] == 1
    assert result["summary"]["outstanding_amount"] == 75.5
    assert result["summary"]["overdue_amount"] == 80.0
    assert result["grounding"]["source"] == "FinanceService.get_receivables"


@pytest.mark.asyncio
async def test_crm_tools_search_and_prepare_without_mutating() -> None:
    search = await crm_tools.SearchCustomersTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"query": "acme", "limit": 5},
    )
    plan = await crm_tools.PrepareCustomerCreateTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"name": "New Buyer", "email": "new@example.com"},
    )

    assert search["customers"][0]["display_name"] == "Acme Corp"
    assert plan["prepared"] is True
    assert plan["requires_confirmation"] is True
    assert plan["grounding"]["limitations"] == ["No customer record has been created."]


@pytest.mark.asyncio
async def test_purchasing_tools_list_and_prepare_order_plan() -> None:
    product_id = uuid4()
    supplier_id = uuid4()

    orders = await purchasing_tools.ListPurchaseOrdersTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "draft", "limit": 5},
    )
    plan = await purchasing_tools.PreparePurchaseOrderTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={
            "supplier_id": str(supplier_id),
            "items": [
                {
                    "product_id": str(product_id),
                    "quantity": 2,
                    "unit_price": "12.50",
                }
            ],
        },
    )

    assert orders["orders"][0]["order_number"] == "PO-1"
    assert plan["estimated_total"] == 25.0
    assert plan["requires_confirmation"] is True


@pytest.mark.asyncio
async def test_audit_tool_filters_and_summarizes_logs() -> None:
    result = await audit_tools.SearchAuditLogsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"action": "update", "entity_type": "user", "limit": 10},
    )

    assert result["count"] == 1
    assert result["logs"][0]["action"] == "update"
    assert result["logs"][0]["entity_type"] == "user"
    assert result["grounding"]["source"] == "AuditService.get_audit_logs"


@pytest.mark.asyncio
async def test_remaining_agent_tools_reject_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid CRM tool arguments"):
        await crm_tools.SearchCustomersTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"query": "", "limit": 5},
        )

    with pytest.raises(ValidationError, match="Invalid purchasing tool arguments"):
        await purchasing_tools.PreparePurchaseOrderTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={
                "supplier_id": str(uuid4()),
                "items": [
                    {
                        "product_id": str(uuid4()),
                        "quantity": 0,
                        "unit_price": "1.00",
                    }
                ],
            },
        )

    with pytest.raises(ValidationError, match="Invalid audit tool arguments"):
        await audit_tools.SearchAuditLogsTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={
                "start_date": "2026-02-01T00:00:00Z",
                "end_date": "2026-01-01T00:00:00Z",
            },
        )
