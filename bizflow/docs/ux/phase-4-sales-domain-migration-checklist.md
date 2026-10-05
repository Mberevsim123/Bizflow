# Phase 4 Sales Domain Migration Checklist

## Scope

Sales is the first full domain migrated after the Catalog reference implementation. It covers:

- Sales dashboard
- Orders list, create flow, and detail workflow
- Quotations list, create flow, and detail workflow
- Invoices list and detail workflow
- Fulfillments list and detail workflow
- Sales AI analysis surfaces

## Implemented Patterns

### Sales Dashboard

- Uses `EnterprisePage` and `EnterprisePageHeader`.
- Replaces card-heavy module navigation with a concise operational index.
- Keeps only functional areas users need to operate Sales: Orders, Quotations, Invoices, and Fulfillments.
- Keeps dashboard AI analysis contextual and action-driven.

### Sales Lists

- Orders, Quotations, Invoices, and Fulfillments use shared enterprise list primitives.
- Standardized filters with `EnterpriseToolbar`.
- Standardized tables with `EnterpriseTableSurface`.
- Standardized empty, error, and status states.
- Preserved row navigation, row actions, pagination, and selected-order AI analysis.

### Sales Detail Pages

- Orders, Quotations, Invoices, and Fulfillments use shared enterprise page/detail patterns.
- Summary values use `EnterpriseMetric`.
- Related record tables use `EnterpriseTableSurface`.
- Status labels use `EnterpriseStatusBadge`.
- Existing sales actions remain intact: status change, conversion, payment recording, shipment, delivery, delete, and AI analysis.

### Sales Forms

- Create Order, Create Quotation, and Create Fulfillment entry points use enterprise page headers.
- Repeated line items use restrained bordered sections instead of card wrappers.
- Mutation error panels use consistent destructive border treatment.
- Existing schemas, hooks, and submission behavior are preserved.

## Route Corrections

- `SALES_ROUTES.ORDER_CREATE` now points to `/sales/orders/create`.
- `SALES_ROUTES.QUOTATION_CREATE` now points to `/sales/quotations/create`.
- Legacy `/new` aliases were aligned to the actual Next.js page files.

## Verification

- `npx tsc --noEmit`
- `npm run lint`
- `npm run build`
