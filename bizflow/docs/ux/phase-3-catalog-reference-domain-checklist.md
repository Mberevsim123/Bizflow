# Phase 3 Catalog Reference Domain Checklist

## Scope

Catalog is the Phase 3 reference implementation for domain modules. It covers the standard operational path every major module should follow:

- Dashboard / module landing page
- List page with filters, table, pagination, row actions, empty state, and AI-assisted bulk analysis
- Detail page with summary metrics, contextual actions, related records, empty states, and AI-assisted record analysis
- Create / edit form with grouped sections and embedded AI draft generation

## Implemented Reference Patterns

### Module Dashboard

- Uses `EnterprisePage` and `EnterprisePageHeader`.
- Presents operational metrics with `EnterpriseMetric`.
- Uses row-based workspace navigation instead of decorative cards.
- Keeps primary actions visible: view products and create product.

### Product List

- Uses `EnterpriseToolbar` for search, status filter, category filter, and selected-record AI action.
- Uses `EnterpriseTableSurface` and the shared table primitives instead of product cards.
- Supports row navigation, selection, pagination, and action menu commands.
- Uses `EnterpriseEmptyState`, `EnterpriseErrorState`, and `EnterpriseStatusBadge`.
- Keeps the existing catalog agent integration for selected product analysis.

### Product Detail

- Uses `EnterprisePage`, `EnterprisePageHeader`, `EnterpriseMetric`, `EnterpriseSection`, `EnterpriseTableSurface`, `EnterpriseEmptyState`, and `EnterpriseStatusBadge`.
- Keeps record-level actions visible: analyze product, edit, add variant, add price, adjust inventory, and delete.
- Preserves the existing variants, pricing, inventory, lifecycle, compliance, and product identity workflows.
- Keeps the existing catalog agent integration for product detail analysis.

### Product Form

- Uses the shared page shell on create and edit routes.
- Groups fields into `Core Identity`, `Classification & Compliance`, and `Inventory Policy`.
- Keeps the existing create-mode AI draft generation workflow.
- Preserves the existing form schema, mutation hooks, route behavior, and field names.

## Reuse Guidance For Remaining Domains

Use Catalog as the reference module when updating Sales, Purchasing, Inventory, Finance, CRM, HR, Projects, Documents, and agent-marketplace workflows:

- Start every module route with `EnterprisePage`.
- Use `EnterprisePageHeader` for domain name, task-oriented title, description, icon, and primary actions.
- Use `EnterpriseMetric` only for compact KPI summaries.
- Use `EnterpriseToolbar` for filters and bulk actions.
- Use `EnterpriseTableSurface` for operational lists and related-record tables.
- Use `EnterpriseSection` for detail and form groupings.
- Use `EnterpriseEmptyState`, `EnterpriseErrorState`, and `EnterpriseStatusBadge` instead of one-off local states.
- Keep embedded AI contextual to the workflow, not decorative.
- Preserve backend contracts, route IDs, resource IDs, and existing domain hooks unless a sprint explicitly targets data behavior.

## Remaining Follow-Up Candidates

- Apply the Catalog reference pattern to Sales as the next high-value domain because it has quote/order flows, list/detail/forms, approvals, and finance/inventory adjacency.
- Add visual regression checks once the app has stable local seed data for Catalog products, prices, and stock balances.
- Consider adding shared form-section helpers if three or more additional domains repeat the same grouped form structure.
