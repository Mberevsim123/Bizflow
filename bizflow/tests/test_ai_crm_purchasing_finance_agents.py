from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.ai.domains import crm as crm_tools
from app.modules.ai.domains import finance as finance_tools
from app.modules.ai.domains import purchasing as purchasing_tools
from app.modules.ai.tools.base import ToolContext

CUSTOMER_TOTAL = 2
PURCHASE_TOTAL = 125.0
RECEIVABLE_BALANCE = 200.0
PAYABLE_BALANCE = 80.0
PIPELINE_WEIGHTED_VALUE = 3000.0
PREPARED_PO_TOTAL = 20.0
NET_EXPOSURE = 120.0


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-agent-domain-test",
    )


class FakeCRMService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_customers(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                display_name="Acme Corp",
                customer_type="business",
                company_name="Acme Corp",
                email="ops@acme.test",
                phone=None,
                industry="Manufacturing",
                status="active",
                credit_limit=Decimal("1000"),
                credit_balance=Decimal("100"),
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ], CUSTOMER_TOTAL

    async def get_customer_detail(self, customer_id, organization_id):
        customer = SimpleNamespace(
            id=customer_id,
            organization_id=organization_id,
            display_name="Acme Corp",
            customer_type="business",
            company_name="Acme Corp",
            email="ops@acme.test",
            phone=None,
            industry="Manufacturing",
            status="active",
            credit_limit=Decimal("1000"),
            credit_balance=Decimal("100"),
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
        contact = SimpleNamespace(
            id=uuid4(),
            customer_id=customer_id,
            supplier_id=None,
            first_name="Ari",
            last_name="Ops",
            email="ari@acme.test",
            phone=None,
            job_title="Ops Lead",
            is_primary=True,
            is_active=True,
        )
        communication = SimpleNamespace(
            id=uuid4(),
            communication_type="email",
            direction="outbound",
            subject="Follow up",
            scheduled_at=None,
            occurred_at=datetime(2026, 1, 2, tzinfo=UTC),
        )
        opportunity = SimpleNamespace(
            id=uuid4(),
            organization_id=organization_id,
            customer_id=customer_id,
            assigned_to=None,
            name="Expansion",
            stage="proposal",
            value=Decimal("5000"),
            probability=60,
            expected_close_date=None,
            actual_close_date=None,
            loss_reason=None,
        )
        return customer, [contact], [communication], [opportunity]

    async def get_suppliers(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                display_name="Supply Co",
                company_name="Supply Co",
                email="sales@supply.test",
                phone=None,
                industry="Wholesale",
                status="active",
                lead_time_days=5,
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ], 1

    async def get_opportunities(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                customer_id=kwargs.get("customer_id") or uuid4(),
                assigned_to=None,
                name="Expansion",
                stage="proposal",
                value=Decimal("5000"),
                probability=60,
                expected_close_date=None,
                actual_close_date=None,
                loss_reason=None,
            )
        ], 1

    async def get_pipeline_summary(self, organization_id):
        del organization_id
        return [
            {"stage": "proposal", "count": 2, "value": 5000.0, "probability": 60}
        ]


class FakePurchasingService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_orders(self, **kwargs):
        order = _fake_purchase_order(kwargs["organization_id"])
        return [order], 1

    async def get_order_details(self, order_id, organization_id):
        order = _fake_purchase_order(organization_id)
        order.id = order_id
        return order

    async def get_requisitions(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                requisition_number="REQ-1",
                title="Restock",
                status="pending_approval",
                priority="high",
                department="Ops",
                requested_by=uuid4(),
                required_date=datetime(2026, 2, 1, tzinfo=UTC),
                converted_order_id=None,
                items=[object()],
            )
        ], 1

    async def get_purchase_summary(self, organization_id):
        return {
            "organization_id": str(organization_id),
            "total_orders": 1,
            "total_purchase_value": PURCHASE_TOTAL,
            "pending_approvals": 1,
            "overdue_orders": 0,
            "by_status": [{"status": "draft", "count": 1}],
        }


class FakeFinanceService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_receivables(self, **kwargs):
        return [_fake_receivable(kwargs["organization_id"])], 1

    async def get_overdue_receivables(self, organization_id):
        return [_fake_receivable(organization_id)]

    async def get_payables(self, **kwargs):
        return [_fake_payable(kwargs["organization_id"])], 1

    async def get_overdue_payables(self, organization_id):
        return [_fake_payable(organization_id)]

    async def get_accounts(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                parent_id=None,
                code="1000",
                name="Cash",
                account_type="asset",
                is_active=True,
                is_system=True,
                normal_balance="debit",
            )
        ], 1

    async def get_periods(self, **kwargs):
        return [
            SimpleNamespace(
                id=uuid4(),
                organization_id=kwargs["organization_id"],
                name="FY2026",
                status="open",
                start_date=datetime(2026, 1, 1, tzinfo=UTC),
                end_date=datetime(2026, 12, 31, tzinfo=UTC),
                closed_at=None,
                closed_by=None,
            )
        ], 1

    async def get_trial_balance(self, organization_id, period_id):
        return {
            "organization_id": str(organization_id),
            "period_id": str(period_id),
            "total_debits": 100.0,
            "total_credits": 100.0,
            "is_balanced": True,
            "items": [],
        }


def _fake_purchase_order(organization_id):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        order_number="PO-1",
        supplier_id=uuid4(),
        supplier=SimpleNamespace(company_name="Supply Co"),
        status="draft",
        order_type="standard",
        currency="USD",
        subtotal=Decimal("100"),
        tax_total=Decimal("25"),
        discount_total=Decimal("0"),
        total=Decimal(str(PURCHASE_TOTAL)),
        order_date=datetime(2026, 1, 1, tzinfo=UTC),
        expected_delivery_date=datetime(2026, 2, 1, tzinfo=UTC),
        payment_terms="net_30",
        notes="Restock",
        items=[
            SimpleNamespace(
                id=uuid4(),
                product_id=uuid4(),
                product=SimpleNamespace(name="Widget"),
                variant_id=None,
                quantity=5,
                quantity_received=0,
                unit_price=Decimal("20"),
                subtotal=Decimal("100"),
                tax_amount=Decimal("25"),
                total=Decimal(str(PURCHASE_TOTAL)),
            )
        ],
    )


def _fake_receivable(organization_id):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        reference_number="AR-1",
        customer_id=uuid4(),
        invoice_id=None,
        status="pending",
        amount=Decimal(str(RECEIVABLE_BALANCE)),
        amount_paid=Decimal("0"),
        balance=Decimal(str(RECEIVABLE_BALANCE)),
        due_date=datetime(2026, 1, 31, tzinfo=UTC),
        is_overdue=lambda: True,
    )


def _fake_payable(organization_id):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        reference_number="AP-1",
        supplier_id=uuid4(),
        purchase_order_id=None,
        status="pending",
        amount=Decimal(str(PAYABLE_BALANCE)),
        amount_paid=Decimal("0"),
        balance=Decimal(str(PAYABLE_BALANCE)),
        due_date=datetime(2026, 1, 31, tzinfo=UTC),
        is_overdue=lambda: True,
    )


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    monkeypatch.setattr(crm_tools, "CRMService", FakeCRMService)
    monkeypatch.setattr(purchasing_tools, "PurchasingService", FakePurchasingService)
    monkeypatch.setattr(finance_tools, "FinanceService", FakeFinanceService)


@pytest.mark.asyncio
async def test_crm_tools_search_detail_supplier_and_pipeline() -> None:
    ctx = _ctx()
    customers = await crm_tools.SearchCustomersTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"query": "acme"},
    )
    detail = await crm_tools.GetCustomerRelationshipSummaryTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"customer_id": str(uuid4())},
    )
    suppliers = await crm_tools.SearchSuppliersTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"query": "supply"},
    )
    pipeline = await crm_tools.AnalyzePipelineTool().execute(
        db=object(),
        ctx=ctx,
        arguments={},
    )

    assert customers["total"] == CUSTOMER_TOTAL
    assert detail["contacts"][0]["is_primary"] is True
    assert suppliers["suppliers"][0]["company_name"] == "Supply Co"
    assert pipeline["analysis"]["weighted_pipeline_value"] == PIPELINE_WEIGHTED_VALUE


@pytest.mark.asyncio
async def test_crm_prepare_customer_create_does_not_mutate() -> None:
    result = await crm_tools.PrepareCustomerCreateTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"display_name": "New Customer", "email": "new@example.com"},
    )

    assert result["prepared"] is True
    assert result["operation"] == "crm.customer.create"
    assert "No customer record has been created." in result["grounding"]["limitations"]


@pytest.mark.asyncio
async def test_purchasing_tools_inspect_summary_and_prepare_order() -> None:
    ctx = _ctx()
    orders = await purchasing_tools.ListPurchaseOrdersTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"status": "draft"},
    )
    order = await purchasing_tools.GetPurchaseOrderTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"order_id": str(uuid4())},
    )
    requisitions = await purchasing_tools.ListPurchaseRequisitionsTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"status": "pending_approval"},
    )
    summary = await purchasing_tools.GetPurchaseSummaryTool().execute(
        db=object(),
        ctx=ctx,
        arguments={},
    )
    prepared = await purchasing_tools.PreparePurchaseOrderTool().execute(
        db=object(),
        ctx=ctx,
        arguments={
            "supplier_id": str(uuid4()),
            "items": [{"product_id": str(uuid4()), "quantity": 2, "unit_price": 10}],
        },
    )

    assert orders["orders"][0]["total"] == PURCHASE_TOTAL
    assert order["order"]["items"][0]["product_name"] == "Widget"
    assert requisitions["requisitions"][0]["priority"] == "high"
    assert summary["summary"]["pending_approvals"] == 1
    assert prepared["estimated_totals"]["total"] == PREPARED_PO_TOTAL


@pytest.mark.asyncio
async def test_finance_tools_are_read_only_and_grounded() -> None:
    ctx = _ctx()
    receivables = await finance_tools.GetOutstandingInvoicesSummaryTool().execute(
        db=object(),
        ctx=ctx,
        arguments={},
    )
    payables = await finance_tools.GetPayablesSummaryTool().execute(
        db=object(),
        ctx=ctx,
        arguments={},
    )
    exposure = await finance_tools.AnalyzeCashExposureTool().execute(
        db=object(),
        ctx=ctx,
        arguments={},
    )
    accounts = await finance_tools.ListFinanceAccountsTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"account_type": "asset"},
    )
    periods = await finance_tools.ListFinancialPeriodsTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"status": "open"},
    )
    trial_balance = await finance_tools.GetTrialBalanceTool().execute(
        db=object(),
        ctx=ctx,
        arguments={"period_id": str(uuid4())},
    )

    assert receivables["summary"]["returned_balance"] == RECEIVABLE_BALANCE
    assert payables["summary"]["returned_balance"] == PAYABLE_BALANCE
    assert exposure["analysis"]["sampled_net_exposure"] == NET_EXPOSURE
    assert accounts["accounts"][0]["code"] == "1000"
    assert periods["periods"][0]["name"] == "FY2026"
    assert trial_balance["trial_balance"]["is_balanced"] is True
    assert "No adjusting journal entry" in trial_balance["grounding"]["limitations"][1]


@pytest.mark.asyncio
async def test_remaining_agent_tools_reject_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid CRM tool arguments"):
        await crm_tools.SearchCustomersTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"limit": 500},
        )

    with pytest.raises(ValidationError, match="Invalid purchasing tool arguments"):
        duplicate_product_id = str(uuid4())
        await purchasing_tools.PreparePurchaseOrderTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={
                "supplier_id": str(uuid4()),
                "items": [
                    {"product_id": duplicate_product_id, "quantity": 1, "unit_price": 5},
                    {"product_id": duplicate_product_id, "quantity": 1, "unit_price": 5},
                ],
            },
        )

    with pytest.raises(ValidationError, match="Invalid finance tool arguments"):
        await finance_tools.GetPayablesSummaryTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"limit": 500},
        )
