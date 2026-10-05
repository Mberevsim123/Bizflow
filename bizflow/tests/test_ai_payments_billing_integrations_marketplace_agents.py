from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.modules.ai.domains import billing as billing_tools
from app.modules.ai.domains import integrations as integration_tools
from app.modules.ai.domains import marketplace as marketplace_tools
from app.modules.ai.domains import payments as payment_tools
from app.modules.ai.tools.base import ToolContext
from app.modules.billing.enums import (
    InvoiceStatus,
    SubscriptionStatus,
)
from app.modules.billing.enums import (
    PaymentStatus as BillingPaymentStatus,
)
from app.modules.integrations.enums import (
    IntegrationStatus,
    IntegrationType,
    WebhookDeliveryStatus,
)
from app.modules.payments.enums import (
    PaymentMethod,
    PaymentProviderCode,
    PaymentPurpose,
    PaymentStatus,
)

EXPECTED_ACTIVE_SUBSCRIPTIONS = 4
EXPECTED_INVOICE_BALANCE_DUE = 100.0


class FakePaymentService:
    def __init__(self, db) -> None:
        self.db = db

    async def list_transactions(self, organization_id, *, limit, offset, status=None, purpose=None):
        del organization_id, limit, offset
        transaction = SimpleNamespace(
            id=uuid4(),
            organization_id=uuid4(),
            internal_reference="BFCOM-1",
            provider=PaymentProviderCode.PAYSTACK,
            provider_reference="PS-1",
            status=status or PaymentStatus.SUCCESS,
            payment_purpose=purpose or PaymentPurpose.COMMERCE_ORDER,
            payment_method=PaymentMethod.CARD,
            amount=Decimal("2500.00"),
            currency="NGN",
            order_id=uuid4(),
            subscription_id=None,
            billing_invoice_id=None,
            created_at=datetime(2026, 1, 15, tzinfo=UTC),
            paid_at=datetime(2026, 1, 15, tzinfo=UTC),
        )
        return [transaction], 1

    async def list_refunds(self, organization_id, *, limit, offset):
        del organization_id, limit, offset
        return [], 0

    async def list_reconciliation_runs(self, organization_id, *, limit, offset):
        del organization_id, limit, offset
        run = SimpleNamespace(
            id=uuid4(),
            provider=PaymentProviderCode.PAYSTACK,
            status="success",
            checked_count=5,
            updated_count=1,
            failed_count=0,
            created_at=datetime(2026, 1, 15, tzinfo=UTC),
            completed_at=datetime(2026, 1, 15, tzinfo=UTC),
        )
        return [run], 1

    async def list_organization_configs(self, organization_id):
        del organization_id
        return [
            SimpleNamespace(
                id=uuid4(),
                provider=PaymentProviderCode.PAYSTACK,
                currency="NGN",
                enabled_payment_methods=["card"],
                settlement_status="active",
                verification_status="verified",
                is_active=True,
                subaccount_id="SUB_123",
            )
        ]


class FakeBillingService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_summary(self, organization_id):
        del organization_id
        return {"active_subscriptions": 4, "mrr": 1200}

    async def get_plans(self, organization_id, *, limit, offset, include_inactive=False):
        del organization_id, limit, offset, include_inactive
        return [SimpleNamespace(id=uuid4(), name="Growth", slug="growth", price=Decimal("99"), currency="USD", billing_period="monthly", is_active=True, is_default=False)], 1

    async def get_subscriptions(self, organization_id, *, limit, offset, customer_id=None, status=None):
        del organization_id, limit, offset, customer_id
        return [SimpleNamespace(id=uuid4(), customer_id=uuid4(), plan_id=uuid4(), status=status or SubscriptionStatus.ACTIVE, start_date=datetime(2026, 1, 1, tzinfo=UTC), end_date=None, trial_end_date=None)], 1

    async def get_invoices(self, organization_id, *, limit, offset, customer_id=None, subscription_id=None, status=None):
        del organization_id, limit, offset, customer_id, subscription_id
        return [SimpleNamespace(id=uuid4(), invoice_number="INV-1", customer_id=uuid4(), subscription_id=uuid4(), status=status or InvoiceStatus.SENT, total=Decimal("120"), amount_paid=Decimal("20"), balance_due=Decimal("100"), currency="USD", due_date=datetime(2026, 1, 31, tzinfo=UTC))], 1

    async def get_payments(self, organization_id, *, limit, offset, invoice_id=None, status=None):
        del organization_id, limit, offset, invoice_id
        return [SimpleNamespace(id=uuid4(), payment_number="PAY-1", invoice_id=uuid4(), status=status or BillingPaymentStatus.COMPLETED, amount=Decimal("20"), currency="USD", payment_method="bank_transfer", payment_date=datetime(2026, 1, 15, tzinfo=UTC))], 1


class FakeIntegrationService:
    def __init__(self, db) -> None:
        self.db = db

    async def get_integrations(self, organization_id, *, limit, offset, **filters):
        del organization_id, limit, offset, filters
        return [SimpleNamespace(id=uuid4(), name="Paystack", type=IntegrationType.PAYMENT, provider="paystack", status=IntegrationStatus.ACTIVE, is_enabled=True, created_at=datetime(2026, 1, 15, tzinfo=UTC))], 1

    async def get_webhooks(self, organization_id, *, limit, offset, **filters):
        del organization_id, limit, offset, filters
        return [SimpleNamespace(id=uuid4(), integration_id=uuid4(), name="Order webhook", events=["order.created"], is_active=True, url="https://hooks.example.com/orders", created_at=datetime(2026, 1, 15, tzinfo=UTC))], 1

    async def get_webhook_deliveries(self, webhook_id, organization_id, limit=50, offset=0):
        del webhook_id, organization_id, limit, offset
        return [SimpleNamespace(id=uuid4(), webhook_id=uuid4(), event_type="order.created", status=WebhookDeliveryStatus.DELIVERED, attempt_count=1, response_status=200, last_attempt_at=datetime(2026, 1, 15, tzinfo=UTC), created_at=datetime(2026, 1, 15, tzinfo=UTC))], 1


class FakeMarketplaceService:
    def __init__(self, db) -> None:
        self.db = db

    async def list_businesses(self, *, limit, offset, search=None):
        del limit, offset, search
        return [SimpleNamespace(id=uuid4(), name="Demo Store", slug="demo-store", status="active", description="A demo storefront")], 1

    async def list_products(self, *, limit, offset, organization_id=None, search=None, category_id=None):
        del limit, offset, organization_id, search, category_id
        return [SimpleNamespace(id=uuid4(), organization_id=uuid4(), name="Widget", sku="W-1", brand="Biz", status="active", base_price=Decimal("10"), currency="USD", is_track_inventory=True)], 1

    async def list_customer_orders(self, *, user_id, limit, offset):
        del user_id, limit, offset
        return [SimpleNamespace(id=uuid4(), organization_id=uuid4(), order_number="SO-1", status="pending", total=Decimal("10"), balance_due=Decimal("10"), currency="USD", created_at=datetime(2026, 1, 15, tzinfo=UTC))], 1


def _ctx() -> ToolContext:
    return ToolContext(
        organization_id=uuid4(),
        user_id=uuid4(),
        conversation_id=uuid4(),
        business_scope_id=uuid4(),
        request_id="req-expansion-agent-test",
    )


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    monkeypatch.setattr(payment_tools, "PaymentService", FakePaymentService)
    monkeypatch.setattr(billing_tools, "BillingService", FakeBillingService)
    monkeypatch.setattr(integration_tools, "IntegrationService", FakeIntegrationService)
    monkeypatch.setattr(marketplace_tools, "MarketplaceService", FakeMarketplaceService)


@pytest.mark.asyncio
async def test_payments_tools_return_grounded_provider_summaries() -> None:
    transactions = await payment_tools.ListPaymentTransactionsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "success", "purpose": "commerce_order"},
    )
    configs = await payment_tools.ListPaymentProviderConfigsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={},
    )

    assert transactions["transactions"][0]["internal_reference"] == "BFCOM-1"
    assert transactions["grounding"]["source"] == "PaymentService.list_transactions"
    assert configs["configs"][0]["has_subaccount"] is True


@pytest.mark.asyncio
async def test_billing_tools_return_summary_and_invoice_facts() -> None:
    summary = await billing_tools.GetBillingSummaryTool().execute(db=object(), ctx=_ctx(), arguments={})
    invoices = await billing_tools.ListBillingInvoicesTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"status": "sent"},
    )

    assert summary["summary"]["active_subscriptions"] == EXPECTED_ACTIVE_SUBSCRIPTIONS
    assert invoices["invoices"][0]["balance_due"] == EXPECTED_INVOICE_BALANCE_DUE
    assert invoices["grounding"]["source"] == "BillingService.get_invoices"


@pytest.mark.asyncio
async def test_integrations_tools_redact_webhook_url_to_host() -> None:
    webhooks = await integration_tools.ListIntegrationWebhooksTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"event": "order.created"},
    )
    deliveries = await integration_tools.ListWebhookDeliveriesTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"webhook_id": str(uuid4())},
    )

    assert webhooks["webhooks"][0]["url_host"] == "hooks.example.com"
    assert "https://" not in webhooks["webhooks"][0]["url_host"]
    assert deliveries["deliveries"][0]["status"] == "delivered"


@pytest.mark.asyncio
async def test_marketplace_tools_return_public_and_customer_scoped_facts() -> None:
    businesses = await marketplace_tools.ListMarketplaceBusinessesTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"search": "demo"},
    )
    products = await marketplace_tools.ListMarketplaceProductsTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={"search": "widget"},
    )
    orders = await marketplace_tools.ListMarketplaceCustomerOrdersTool().execute(
        db=object(),
        ctx=_ctx(),
        arguments={},
    )

    assert businesses["businesses"][0]["slug"] == "demo-store"
    assert products["products"][0]["sku"] == "W-1"
    assert orders["orders"][0]["order_number"] == "SO-1"


@pytest.mark.asyncio
async def test_expansion_agent_tools_reject_malformed_arguments() -> None:
    with pytest.raises(ValidationError, match="Invalid payments tool arguments"):
        await payment_tools.ListPaymentTransactionsTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={"limit": 0},
        )
    with pytest.raises(ValidationError, match="Invalid integrations tool arguments"):
        await integration_tools.ListWebhookDeliveriesTool().execute(
            db=object(),
            ctx=_ctx(),
            arguments={},
        )
