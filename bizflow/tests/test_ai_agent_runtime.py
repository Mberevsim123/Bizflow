from __future__ import annotations

from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.ai.enums import ToolCategory
from app.modules.ai.runtime import (
    AgentContext,
    AgentDomain,
    AgentRegistry,
    AgentRuntime,
    RoutingConfidence,
    build_default_agent_registry,
    extract_permission_codes,
    sanitize_ui_context,
)
from app.modules.ai.tools.base import BaseBizFlowTool, ToolContext
from app.modules.ai.tools.registry import ToolRegistry

MIN_EXPECTED_COLLABORATORS = 3


class FakeTool(BaseBizFlowTool):
    description = "Fake tool for runtime tests"
    category = ToolCategory.READ
    required_permission = "ai.fake.read"

    def __init__(self, name: str) -> None:
        self.name = name

    async def execute(self, db, ctx: ToolContext, arguments):
        del db, ctx, arguments
        return {"ok": True}

    def get_parameters_schema(self):
        return {"type": "object", "properties": {}}


def _runtime_with_default_tools() -> AgentRuntime:
    tools = ToolRegistry()
    for name in (
        "search_knowledge_base",
        "inspect_file_chunks",
        "web_search",
        "search_catalog_products",
        "get_catalog_product",
        "list_catalog_categories",
        "create_catalog_product",
        "prepare_catalog_product_update",
        "check_inventory_stock",
        "analyze_inventory_low_stock",
        "list_inventory_movements",
        "list_inventory_reservations",
        "prepare_inventory_movement",
        "prepare_inventory_transfer",
        "get_sales_performance_summary",
        "list_sales_orders",
        "analyze_sales_performance",
        "get_business_metrics_report",
        "compare_business_metrics",
        "analyze_sales_trend",
        "get_outstanding_invoices_summary",
        "get_payables_summary",
        "analyze_cash_exposure",
        "list_finance_accounts",
        "list_financial_periods",
        "get_trial_balance",
        "search_customers",
        "get_customer_relationship_summary",
        "search_suppliers",
        "list_crm_opportunities",
        "analyze_crm_pipeline",
        "prepare_customer_create",
        "list_purchase_orders",
        "get_purchase_order",
        "list_purchase_requisitions",
        "get_purchase_summary",
        "prepare_purchase_order",
        "search_audit_logs",
        "list_payment_transactions",
        "list_payment_refunds",
        "list_payment_reconciliation_runs",
        "list_payment_provider_configs",
        "get_billing_summary",
        "list_billing_plans",
        "list_billing_subscriptions",
        "list_billing_invoices",
        "list_billing_payments",
        "list_integrations",
        "list_integration_webhooks",
        "list_webhook_deliveries",
        "list_marketplace_businesses",
        "list_marketplace_products",
        "list_marketplace_customer_orders",
    ):
        tools.register(FakeTool(name))
    return AgentRuntime(
        agent_registry=build_default_agent_registry(),
        tools=tools,
    )


def _agent_context(ui_context=None) -> AgentContext:
    return AgentContext(
        actor_id=uuid4(),
        organization_id=uuid4(),
        business_scope_id=uuid4(),
        permissions=frozenset({"catalog.product.read"}),
        request_id="req-test",
        conversation_id=uuid4(),
        ui_context=sanitize_ui_context(ui_context),
    )


def test_agent_context_is_immutable_and_server_authoritative() -> None:
    ctx = _agent_context(
        {
            "module": "catalog",
            "organization_id": str(uuid4()),
            "permissions": ["access.role.manage"],
        }
    )

    assert ctx.ui_context.module == "catalog"
    assert not hasattr(ctx.ui_context, "organization_id")
    assert ctx.permissions == frozenset({"catalog.product.read"})

    with pytest.raises(FrozenInstanceError):
        ctx.organization_id = uuid4()  # type: ignore[misc]


def test_default_runtime_routes_catalog_requests_to_catalog_tools_only() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Find products with SKU ABC-123 in the catalog",
    )

    assert result.route.agent_id == "catalog_agent"
    assert result.route.domain == AgentDomain.CATALOG
    assert result.route.confidence in {
        RoutingConfidence.MEDIUM,
        RoutingConfidence.HIGH,
    }
    assert {tool["name"] for tool in result.tool_specs} == {
        "create_catalog_product",
        "get_catalog_product",
        "list_catalog_categories",
        "prepare_catalog_product_update",
        "search_catalog_products",
        "search_knowledge_base",
    }


def test_runtime_uses_safe_ui_context_as_hint_not_authority() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(
            {
                "module": "inventory",
                "organization_id": str(uuid4()),
                "permissions": ["inventory.stock.adjust"],
            }
        ),
        user_message="What am I looking at?",
    )

    assert result.route.agent_id == "inventory_agent"
    assert {tool["name"] for tool in result.tool_specs} == {
        "analyze_inventory_low_stock",
        "check_inventory_stock",
        "list_inventory_movements",
        "list_inventory_reservations",
        "prepare_inventory_movement",
        "prepare_inventory_transfer",
        "search_knowledge_base",
    }


def test_runtime_falls_back_to_assistant_for_unknown_intent() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Draft a concise meeting agenda",
    )

    assert result.route.agent_id == "bizflow_assistant"
    assert result.route.domain == AgentDomain.ASSISTANT
    assert {tool["name"] for tool in result.tool_specs} == {
        "search_knowledge_base",
        "inspect_file_chunks",
        "web_search",
    }


def test_default_runtime_routes_sales_requests_to_sales_tools_only() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Investigate this month's sales orders and revenue performance",
    )

    assert result.route.agent_id == "sales_agent"
    assert result.route.domain == AgentDomain.SALES
    assert {tool["name"] for tool in result.tool_specs} == {
        "analyze_sales_performance",
        "get_sales_performance_summary",
        "list_sales_orders",
        "search_knowledge_base",
    }
    assert "create_sales_order" not in {tool["name"] for tool in result.tool_specs}


def test_default_runtime_routes_analytics_requests_to_analytics_tools_only() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Compare KPI trend analytics for the dashboard",
    )

    assert result.route.agent_id == "analytics_agent"
    assert result.route.domain == AgentDomain.ANALYTICS
    assert {tool["name"] for tool in result.tool_specs} == {
        "analyze_sales_trend",
        "compare_business_metrics",
        "get_business_metrics_report",
        "search_knowledge_base",
    }


@pytest.mark.parametrize(
    ("message", "agent_id", "domain", "expected_tools"),
    [
        (
            "Show failed payments and reconciliation issues for Paystack",
            "payments_agent",
            AgentDomain.PAYMENTS,
            {
                "list_payment_transactions",
                "list_payment_refunds",
                "list_payment_reconciliation_runs",
                "list_payment_provider_configs",
                "search_knowledge_base",
            },
        ),
        (
            "Summarize billing subscriptions, plans, usage and invoices",
            "billing_agent",
            AgentDomain.BILLING,
            {
                "get_billing_summary",
                "list_billing_plans",
                "list_billing_subscriptions",
                "list_billing_invoices",
                "list_billing_payments",
                "search_knowledge_base",
            },
        ),
        (
            "Check integration webhook delivery failures",
            "integrations_agent",
            AgentDomain.INTEGRATIONS,
            {
                "list_integrations",
                "list_integration_webhooks",
                "list_webhook_deliveries",
                "search_knowledge_base",
            },
        ),
        (
            "Find marketplace storefront products and customer orders",
            "marketplace_agent",
            AgentDomain.MARKETPLACE,
            {
                "list_marketplace_businesses",
                "list_marketplace_products",
                "list_marketplace_customer_orders",
                "search_knowledge_base",
            },
        ),
    ],
)
def test_default_runtime_routes_expansion_agents_to_scoped_tools(
    message,
    agent_id,
    domain,
    expected_tools,
) -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message=message,
    )

    assert result.route.agent_id == agent_id
    assert result.route.domain == domain
    assert {tool["name"] for tool in result.tool_specs} == expected_tools


def test_runtime_orchestrates_cross_domain_questions_with_specialist_tool_union() -> None:
    runtime = _runtime_with_default_tools()

    result = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message=(
            "Compare inventory stock risk with sales orders and finance invoice exposure"
        ),
    )

    assert result.route.agent_id == "bizflow_assistant"
    assert result.route.intent == "assistant.cross_domain"
    collaborator_ids = {route.agent_id for route in result.collaborating_routes}
    assert {"inventory_agent", "sales_agent", "finance_agent"} <= collaborator_ids

    exposed_tools = {tool["name"] for tool in result.tool_specs}
    assert "check_inventory_stock" in exposed_tools
    assert "get_sales_performance_summary" in exposed_tools
    assert "get_outstanding_invoices_summary" in exposed_tools
    assert result.execution_limits["collaborating_agent_count"] >= MIN_EXPECTED_COLLABORATORS


def test_default_runtime_routes_remaining_operational_domains() -> None:
    runtime = _runtime_with_default_tools()

    finance = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Show overdue receivables and finance invoice exposure",
    )
    assert finance.route.agent_id == "finance_agent"
    assert {tool["name"] for tool in finance.tool_specs} == {
        "analyze_cash_exposure",
        "get_payables_summary",
        "get_outstanding_invoices_summary",
        "get_trial_balance",
        "list_finance_accounts",
        "list_financial_periods",
        "search_knowledge_base",
    }

    crm = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Find this customer in CRM and prepare a customer profile",
    )
    assert crm.route.agent_id == "crm_agent"
    assert {tool["name"] for tool in crm.tool_specs} == {
        "analyze_crm_pipeline",
        "get_customer_relationship_summary",
        "list_crm_opportunities",
        "prepare_customer_create",
        "search_customers",
        "search_suppliers",
        "search_knowledge_base",
    }

    purchasing = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Review purchasing POs and prepare a purchase order for restock",
    )
    assert purchasing.route.agent_id == "purchasing_agent"
    assert {tool["name"] for tool in purchasing.tool_specs} == {
        "get_purchase_order",
        "get_purchase_summary",
        "list_purchase_requisitions",
        "list_purchase_orders",
        "prepare_purchase_order",
        "search_knowledge_base",
    }

    audit = runtime.prepare_turn(
        ctx=_agent_context(),
        user_message="Search audit logs for security compliance events",
    )
    assert audit.route.agent_id == "audit_agent"
    assert {tool["name"] for tool in audit.tool_specs} == {
        "search_audit_logs",
        "search_knowledge_base",
    }


def test_agent_registry_rejects_conflicting_duplicate_definition() -> None:
    registry = AgentRegistry()
    assistant = build_default_agent_registry().get_or_raise("bizflow_assistant")
    registry.register(assistant)

    with pytest.raises(Exception, match="already registered"):
        registry.register(
            build_default_agent_registry().get_or_raise("catalog_agent").__class__(
                identifier="bizflow_assistant",
                domain=AgentDomain.CATALOG,
                purpose="Conflicting duplicate",
                system_instructions="Different instructions",
                supported_intents=("catalog.user_request",),
                available_tools=("search_catalog_products",),
            )
        )


def test_extract_permission_codes_reads_access_assignments() -> None:
    assignments = [
        SimpleNamespace(
            role=SimpleNamespace(
                role_permissions=[
                    SimpleNamespace(
                        permission=SimpleNamespace(code="catalog.product.read")
                    ),
                    SimpleNamespace(
                        permission=SimpleNamespace(code="inventory.stock.read")
                    ),
                ]
            )
        ),
        SimpleNamespace(role=None),
    ]

    assert extract_permission_codes(assignments) == frozenset(
        {"catalog.product.read", "inventory.stock.read"}
    )
