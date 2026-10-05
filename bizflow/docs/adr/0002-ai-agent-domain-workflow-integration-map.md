# ADR 0002: AI Agent Domain Workflow Integration Map

Status: Accepted for Sprint 0 discovery

Date: 2026-10-02

## Context

Backend AI agents already exist in `app.modules.ai.runtime.build_default_agent_registry`.
The next implementation track must integrate those existing agents into normal
domain workflows. It must not create separate per-agent applications, chats,
dashboards, or alternate business flows.

The current operational execution contract is:

- Primary execution endpoint: `POST /ai/chat` with `ChatRequest.context`.
- Tool inventory endpoint: `GET /ai/tools`.
- Confirmation endpoint: `POST /ai/tools/confirm`.
- Routing source of truth: server-side `AgentRegistry` and `AgentRouter`.
- Tool execution source of truth: `AIToolExecutor`.
- Security source of truth: authentication, active organization,
  `business_scope_id`, tool allowlist, AI control policy, RBAC permission,
  risk/approval policy, domain services, transaction, and audit records.

Frontend context from existing pages is currently non-authoritative and shaped
as `AIUIContext` in `bizflow-ui/features/ai/types.ts`. The existing helper
`buildAIContextFromPath` can infer `route`, `module`, `resource`, and one
`selected_resource_id`, but Sprint 1 needs a richer workflow action payload for
form/list/detail/dashboard integrations.

## Integration Rules

- Frontend mappings describe UX only. They do not grant permission or authority.
- Domain workflows remain primary. AI fills forms, prepares drafts, analyzes
  current screens, or triggers already-authorized backend tools.
- Direct execution is enabled only where a registered backend tool exists and
  the backend policy/confirmation path allows it.
- Navigation must use deterministic frontend route IDs, never model-generated
  URLs.
- React Query invalidation must use the existing domain query-key factories and
  only invalidate affected domains.

## Existing Backend Agents

| Agent | Domain | Supported intents | Notes |
| --- | --- | --- | --- |
| `bizflow_assistant` | `assistant` | `assistant.general` | Keep as the global Bflow Assistant. Not a domain workflow agent. |
| `catalog_agent` | `catalog` | `catalog.user_request`, `catalog.contextual_request` | Product/category reasoning and product create/update tools. |
| `inventory_agent` | `inventory` | `inventory.user_request`, `inventory.contextual_request` | Stock inspection, low-stock analysis, movement/transfer preparation. |
| `sales_agent` | `sales` | `sales.user_request`, `sales.contextual_request` | Sales performance and order inspection. Registry currently omits `create_sales_order` even though the tool exists. |
| `analytics_agent` | `analytics` | `analytics.user_request`, `analytics.contextual_request` | KPI/report analysis. |
| `finance_agent` | `finance` | `finance.user_request`, `finance.contextual_request` | Receivables, payables, accounts, periods, trial balance, cash exposure. |
| `crm_agent` | `crm` | `crm.user_request`, `crm.contextual_request` | Customers, suppliers, opportunities, pipeline, customer create preparation. |
| `purchasing_agent` | `purchasing` | `purchasing.user_request`, `purchasing.contextual_request` | Purchase orders, requisitions, summary, purchase order preparation. |
| `audit_agent` | `audit` | `audit.user_request`, `audit.contextual_request` | Audit log and compliance event inspection. |
| `payments_agent` | `payments` | `payments.user_request`, `payments.contextual_request` | Payment transactions, refunds, reconciliation runs, provider config status. |
| `billing_agent` | `billing` | `billing.user_request`, `billing.contextual_request` | Billing summary, plans, subscriptions, invoices, payments. |
| `integrations_agent` | `integrations` | `integrations.user_request`, `integrations.contextual_request` | Integration, webhook, and delivery inspection. |
| `marketplace_agent` | `marketplace` | `marketplace.user_request`, `marketplace.contextual_request` | Marketplace businesses/products/customer orders. |

All specialist agents also expose `search_knowledge_base`.

## Agent To Workflow Map

### Catalog

Frontend domain: `/catalog`, `components/catalog`, `features/catalog`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `search_catalog_products` | `catalog.product.read` | low / no | Search products by name, SKU, or category | Product list, product picker contexts | List/detail assist; selected IDs should be passed as IDs only. |
| `get_catalog_product` | `catalog.product.read` | low / no | Retrieve one product | Product detail | Detail analysis grounded in server-fetched product. |
| `list_catalog_categories` | `catalog.category.read` | low / no | List category tree | Product/category forms | AI draft classification/category suggestion. |
| `create_catalog_product` | `catalog.product.create` | medium / yes | Direct product creation | Create Product | Pattern B only after backend confirmation; invalidate `catalogKeys.products.all`; navigate to product detail. |
| `prepare_catalog_product_update` | `catalog.product.update` | low / no | Prepare update plan without mutation | Product detail/edit | Pattern A update draft; do not overwrite user edits silently. |

First reference slice: `Catalog -> Products -> Create Product` adds `Generate with AI`
inside `components/catalog/product-form.tsx`, validates a structured product
draft against `createProductSchema`, and fills only safe empty fields unless the
user explicitly asks to replace values.

### Inventory

Frontend domain: `/inventory`, `components/inventory`, `features/inventory`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `check_inventory_stock` | `inventory.stock.read` | low / no | Stock balances and low-stock filter | Dashboard, balances, product/warehouse selectors | Dashboard/list analysis cards inside existing inventory UI. |
| `analyze_inventory_low_stock` | `inventory.stock.read` | low / no | Replenishment recommendations | Dashboard, alerts | Pattern A recommendations with links to balances/transfers. |
| `list_inventory_movements` | `inventory.movement.read` | low / no | Movement history | Movements list | Explain movement history and anomalies. |
| `list_inventory_reservations` | `inventory.reservation.read` | low / no | Reservation inspection | Reservations list | Explain committed/unavailable stock. |
| `prepare_inventory_movement` | `inventory.movement.create` | medium / yes | Prepare movement plan, no stock change | Movement/create and balance adjust | Pattern A draft only; backend tool still requests confirmation. |
| `prepare_inventory_transfer` | `inventory.transfer.create` | medium / yes | Prepare transfer plan, no stock change | Transfers/create | Pattern A transfer draft. |

### Sales

Frontend domain: `/sales`, `components/sales`, `features/sales`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `get_sales_performance_summary` | `sales.order.read` | low / no | Performance summary | Sales dashboard | Inline sales intelligence summary. |
| `list_sales_orders` | `sales.order.read` | low / no | Order list/filter inspection | Orders list/detail | Explain order state and selected orders. |
| `analyze_sales_performance` | `sales.order.read` | low / no | Sales trend/performance analysis | Dashboard, reports | Dashboard analysis. |
| `create_sales_order` | `sales.order.create` | high / yes | Direct order creation | Orders/create | Tool exists but is not in `sales_agent.available_tools`; do not expose until registry allowlist includes it. |

### CRM

Frontend domain: `/crm`, `components/crm`, `features/crm`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `search_customers` | `crm.customer.read` | low / no | Customer search | Customers list/detail | Customer lookup and selected-customer assistance. |
| `get_customer_relationship_summary` | `crm.customer.read` | low / no | Customer relationship summary | Customer detail | Inline customer summary. |
| `search_suppliers` | `crm.supplier.read` | low / no | Supplier search | Suppliers list/detail | Supplier lookup for purchasing context. |
| `list_crm_opportunities` | `crm.opportunity.read` | low / no | Opportunity listing | Opportunities list/detail | Opportunity list analysis. |
| `analyze_crm_pipeline` | `crm.opportunity.read` | low / no | Pipeline totals by stage | CRM dashboard/opportunities | Pipeline intelligence inside existing UI. |
| `prepare_customer_create` | `crm.customer.create` | medium / yes | Validate and prepare customer create payload | Customers/create | Pattern A form draft; no separate customer AI page. |

### Purchasing

Frontend domain: `/purchasing`, `components/purchasing`, `features/purchasing`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `list_purchase_orders` | `purchasing.po.read` | low / no | Purchase order listing | Orders list/detail | Explain selected orders/statuses. |
| `get_purchase_order` | `purchasing.po.read` | low / no | Purchase order details | Order detail | Inline order summary. |
| `list_purchase_requisitions` | `purchasing.requisition.read` | low / no | Requisition list | Requisitions list/detail | Analyze requisition backlog. |
| `get_purchase_summary` | `purchasing.po.read` | low / no | Purchasing totals/pending/overdue summary | Purchasing dashboard | Dashboard intelligence. |
| `prepare_purchase_order` | `purchasing.po.create` | high / yes | Validate draft purchase order without creating | Orders/create | Pattern A purchase order draft. |

### Finance

Frontend domain: `/finance`, `components/finance`, `features/finance`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `get_outstanding_invoices_summary` | `finance.invoice.read` | low / no | AR totals and overdue exposure | Receivables/dashboard | Inline AR risk summary. |
| `get_payables_summary` | `finance.payable.read` | low / no | AP totals and overdue exposure | Payables/dashboard | Inline AP risk summary. |
| `analyze_cash_exposure` | `finance.report.read` | low / no | Compare receivables and payables | Finance dashboard | Cash exposure analysis only; no financial mutation. |
| `list_finance_accounts` | `finance.account.read` | low / no | Account list | Accounts page | Account lookup/explanation. |
| `list_financial_periods` | `finance.period.read` | low / no | Period list by status | Periods page | Period status explanation. |
| `get_trial_balance` | `finance.report.read` | low / no | Trial balance for a period | Trial balance page | Trial balance explanation. |

### Analytics

Frontend domain: `/analytics`, `components/analytics`, `features/analytics`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `get_business_metrics_report` | `analytics.report.read` | low / no | Tenant metric report | Analytics dashboard/reports | Inline report explanation. |
| `compare_business_metrics` | `analytics.report.read` | low / no | Compare supported domains | Dashboards/reports | Cross-metric comparison rendered in existing report UX. |
| `analyze_sales_trend` | `analytics.report.read` | low / no | Current vs previous sales window | Analytics dashboard | Sales trend insight. |

### Audit

Frontend domain: `/audit`, `components/audit`, `features/audit`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `search_audit_logs` | `audit.log.read` | medium / no | Audit log query by actor/action/entity/date | Audit log page | Summarize/filter current audit view; cite returned records only. |

### Payments

Frontend domain: `/payments`, `components/payments`, `features/payments`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `list_payment_transactions` | `payments.transaction.read` | low / no | Transaction inspection | Payments dashboard/transactions | Explain payment state and failures. |
| `list_payment_refunds` | `payments.transaction.read` | low / no | Refund inspection | Payments dashboard | Refund analysis. |
| `list_payment_reconciliation_runs` | `payments.reconciliation.read` | low / no | Reconciliation history | Payments dashboard | Reconciliation status summary. |
| `list_payment_provider_configs` | `payments.config.read` | low / no | Non-secret provider config status | Payments settings/dashboard | Provider health/status only; never expose secrets. |

### Billing

Frontend domain: `/billing`, `components/billing`, `features/billing`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `get_billing_summary` | `billing.summary.read` | low / no | Billing summary metrics | Billing dashboard | Inline billing intelligence. |
| `list_billing_plans` | `billing.plan.read` | low / no | Plan listing | Plans page | Plan explanation/comparison. |
| `list_billing_subscriptions` | `billing.subscription.read` | low / no | Subscription listing | Subscriptions page | Subscription status analysis. |
| `list_billing_invoices` | `billing.invoice.read` | low / no | Invoice listing | Invoices page | Invoice aging/status explanation. |
| `list_billing_payments` | `billing.payment.read` | low / no | Billing payments | Invoices/dashboard | Payment status explanation. |

### Integrations

Frontend domain: `/integrations`, `components/integrations`, `features/integrations`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `list_integrations` | `integrations.integration.read` | low / no | Integration status listing | Integrations page | Integration health summary. |
| `list_integration_webhooks` | `integrations.webhook.read` | low / no | Webhook config listing without secrets | Webhooks page | Webhook configuration summary. |
| `list_webhook_deliveries` | `integrations.webhook.read` | low / no | Delivery attempts/statuses | Webhooks page | Delivery failure analysis. |

### Marketplace

Frontend domain: `/marketplace`, `/businesses`, `/products`, `/orders`, `/cart`,
`/returns`, `components/customer`, `features/marketplace`.

| Tool | Permission | Risk/confirmation | Supported operation | Existing frontend workflow | Required integration |
| --- | --- | --- | --- | --- | --- |
| `list_marketplace_businesses` | none | low / no | Visible marketplace businesses | Marketplace/businesses pages | Discovery assistance. |
| `list_marketplace_products` | none | low / no | Visible marketplace products | Marketplace/products pages | Product discovery/filter help. |
| `list_marketplace_customer_orders` | none | low / no | Current user's marketplace orders | Orders page | Order status explanation. |

## Sprint 1 Requirements Derived From The Map

Implement shared frontend infrastructure only:

- `AgentDomainContext` / `AgentActionRequest` types with domain, resource,
  action, route, resource IDs, selected IDs, and form context.
- Non-streaming domain agent action client built on the existing `/ai/chat`
  contract until a narrower backend endpoint is added.
- `useAgentAction` hook for loading/error state and structured result handling.
- Structured result validators for drafts, navigation, direct execution, and
  analysis results.
- Deterministic route registry for domain route IDs.
- Query invalidation dispatcher keyed by domain/resource/action.
- A safe form draft merge helper that preserves existing user-entered values by
  default.

No domain-specific broad implementation belongs in Sprint 1.

## Sprint 2 Reference Slice

Catalog Product create is the first production vertical:

- Add `Generate with AI` inside the existing product form.
- Send `{ domain: "catalog", resource: "product", action:
  "generate_create_draft", formContext }` as non-authoritative context.
- Require a typed structured draft result before applying values.
- Validate with the existing catalog schema before touching form state.
- Preserve user-entered values unless replace is explicit.
- Use existing create/update hooks for final user submission.
- For direct creation, rely on `create_catalog_product`, confirmation, and
  `catalogKeys.products.all` invalidation.

## Known Gaps Before Sprint 1

- There is no dedicated structured domain-agent action endpoint yet; current
  execution goes through chat. Sprint 1 should either wrap `/ai/chat` safely or
  add a small compatible backend endpoint that reuses the existing runtime.
- Current frontend `AIUIContext` lacks `action`, `resourceId`,
  `selectedResourceIds`, and typed `formContext`.
- Existing `buildAIContextFromPath` only infers a single selected resource ID.
- `sales_agent` does not expose `create_sales_order` in `available_tools`,
  although the tool is registered; do not expose direct sales order AI creation
  until this allowlist is intentionally changed.
- Some existing AI UI from prior work exposes an agent directory; do not expand
  it for this integration track because the prompt requires normal workflow
  integration instead of separate agent dashboards.
