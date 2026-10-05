# ADR 0001: Tenant-Scoped Entity Selection And Identifier Boundaries

## Status

Accepted

## Context

BizFlow is a multi-tenant ERP. Users work with business entities such as warehouses, products, customers, orders, invoices, roles, and memberships. The system stores and transmits stable internal identifiers for those entities, but users should not be required to enter or paste those identifiers in production workflows.

The application also has to preserve organization isolation. A user can belong to multiple organizations with different roles and permissions in each organization. Authorization is therefore evaluated against the active organization context, not against a global user role.

BizFlow is currently a modular monolith. As the product grows, tenant isolation and request routing may move behind an API gateway and separate services. The frontend and service contracts should already align with that future shape.

## Decision

User-facing forms must present controlled business-entity selectors instead of raw internal ID inputs.

Examples:

- A warehouse field displays warehouse name, location, and code, while submitting `warehouse_id`.
- A product field displays product name and SKU, while submitting `product_id`.
- A variant field is dependent on the selected product, while submitting `variant_id`.
- A reference field displays a business document number and party summary, while submitting `reference_id`.

Internal IDs remain valid API contract fields. They are not user-facing interaction labels.

Tenant context is carried through the shared authenticated request path. In the current frontend, the shared API client attaches `X-Organization-ID` from the active organization store. Query keys for tenant-scoped lists must include organization context where the hook owns the context explicitly. Backend services must continue to validate tenant boundaries server-side and must not trust foreign keys simply because a request contains a valid UUID.

When BizFlow migrates toward microservices, an API gateway can own organization context resolution and enforcement:

- authenticate the user;
- resolve or validate the active organization;
- attach trusted tenant context to downstream service calls;
- reject requests where the user lacks organization membership or permission;
- prevent cross-tenant foreign-key access before requests reach domain services where practical.

Domain services must still validate ownership of referenced entities because the gateway is a boundary, not the only security layer.

## Consequences

- Users select entities by business meaning, not by internal identifiers.
- Frontend forms continue submitting existing ID-based API payloads.
- Existing backend contracts remain stable during modular-monolith development.
- Cross-tenant isolation remains enforceable in backend services now and movable to an API gateway later.
- New forms should reuse entity selector components instead of adding text inputs for foreign keys.

## Implementation Guidance

- Do not label production fields as `Warehouse ID`, `Product ID`, `Variant ID`, `Reference ID`, or similar.
- Do not expose UUIDs as the primary option label outside administrative/debug screens.
- Clear dependent selectors when their parent changes, such as clearing `variant_id` when `product_id` changes.
- Fetch selector options through organization-scoped hooks or endpoints.
- Keep backend validation for organization membership, permission, entity ownership, and foreign-key relationship correctness.
