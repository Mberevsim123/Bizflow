# Phase 2 Application Shell Checklist

Phase 2 refines the global BizFlow shell while preserving routing, permissions, and module functionality.

## Prompt Requirements

- **Sidebar:** Refined in `components/layout/sidebar.tsx`.
  - Permission-aware behavior preserved through `usePermissions`.
  - Modular architecture is clearer through Organization, Workspaces, and Operations groups.
  - Reduced decoration, shadows, oversized icons, and generic AI naming.

- **Top navigation:** Refined in `components/layout/header.tsx`.
  - Height and spacing tightened.
  - Global Bflow Assistant remains available but is not a dominant primary CTA.

- **Organization switcher:** Refined in `components/layout/organization-selector.tsx`.
  - Calmer enterprise styling.
  - Existing organization switching and permission invalidation behavior preserved.

- **Global search:** Reworked in `components/layout/header.tsx`.
  - Removed navigation to missing `/search` route.
  - Added permission-aware shell destination search.
  - Supports keyboard open with Cmd/Ctrl+K and Escape close.
  - Navigates only to existing app routes.

- **User menu:** Refined in `components/layout/user-menu.tsx`.
  - Removed missing `/support` route.
  - Preserved profile, settings, billing, and logout behavior.

- **Breadcrumbs:** Refined in `components/layout/breadcrumb.tsx`.
  - Preserves route context.
  - Uses Bflow Assistant naming consistently.

- **Mobile navigation:** Refined in `components/layout/mobile-nav.tsx`.
  - Calmer bottom navigation treatment.
  - Touch target behavior preserved.
  - Business/customer context behavior preserved.

## Verification

- No shell references to missing `/search` or `/support` routes.
- No old generic `Ask AI` or `AI Assistant` labels in shell navigation.
- TypeScript passed after changes.

## Phase 2 Boundary

Phase 2 does not redesign domain pages. Domain reference implementation begins in Phase 3.
