# BizFlow Frontend UI/UX Audit and Design System Plan

## Current-State Assessment

BizFlow already has a strong modular frontend foundation: domain folders, shadcn/ui primitives, Tailwind styling, route-level layout, permission-aware navigation, and reusable domain helpers. The main issue is not architecture. The issue is consistency: page anatomy, table density, forms, cards, AI affordances, and shell styling vary by module.

## UX Problems Ranked by Severity

1. **High: Inconsistent page anatomy.** Modules use different header, section, metric, loading, and empty-state patterns.
2. **High: Excessive card reliance.** Several dashboards and details represent page structure as stacked cards instead of clean sections and tables.
3. **High: Table standards are incomplete.** Tables exist but lack a shared standard for density, toolbar placement, status treatment, selection, pagination, and row actions.
4. **Medium: Forms vary by module.** Long forms often rely on card containers and inconsistent action placement.
5. **Medium: AI visibility is inconsistent.** Embedded AI actions exist, but labels and visual prominence need contextual discipline.
6. **Medium: Shell needed calmer enterprise treatment.** Navigation was functional but too visually decorative for daily ERP use.
7. **Medium: Responsive behavior is uneven.** Mobile navigation exists, but tables and secondary controls need explicit per-module patterns.
8. **Low: Accessibility needs continuous tightening.** Focus, labels, Radix dialog focus, and semantic structures are mostly present but must be preserved during migration.

## Existing Components Worth Preserving

- shadcn/ui primitives in `components/ui`
- global dashboard shell: `Sidebar`, `Header`, `Breadcrumb`, `MobileNav`
- permission-aware navigation via `usePermissions` and `PermissionGuard`
- domain UI helper files such as `inventory-ui.tsx` and `finance-ui.tsx`
- existing domain forms and tables, migrated incrementally rather than rewritten
- existing global Bflow Assistant and embedded domain-agent action patterns

## Proposed BizFlow Design System

Use one internal design system layer on top of shadcn/ui:

- design tokens in `app/globals.css`
- enterprise layout primitives in `components/shared/enterprise-ui.tsx`
- shadcn-based controls for buttons, inputs, badges, dialogs, sheets, dropdowns, tooltips, tabs, tables, loading, empty, and error states
- module helper layers that re-export/adapt shared primitives instead of creating unique design languages

## Application Shell Redesign

The shell should remain:

- collapsible sidebar
- top navigation and global search
- organization context
- breadcrumb/page context
- main workspace

Refinements:

- calmer sidebar surface
- clearer module grouping
- permission behavior unchanged
- global Bflow Assistant available but not visually dominant
- mobile navigation simple and touch-safe

## Standard Page Anatomy

Every domain page should converge on:

1. Breadcrumb/context
2. Page header with title, concise description, and one primary action
3. Optional tabs
4. Contextual toolbar with search, filters, view controls, and secondary actions
5. Primary workspace: table, form, dashboard, or detail view

Avoid repeated page title cards and nested cards.

## Table Standard

Tables should use:

- dense readable rows
- sticky-capable header styling
- search and filters in a toolbar above the table
- status badges from one semantic status system
- selection and bulk actions where useful
- contextual row actions in menus
- consistent loading, empty, and error states
- pagination/footer where backend supports it

## Form Standard

Forms should use:

- clear labels
- logical sections, not unrelated cards
- consistent control heights
- inline validation
- descriptions only where useful
- one obvious primary action and a secondary cancel/back action
- progressive disclosure for advanced fields
- embedded AI buttons near the field/workflow they enhance

## AI Interaction Standard

AI is an embedded capability, not a second UI system.

Use contextual verbs:

- Generate with AI
- Analyze Stock
- Generate Draft
- Summarize

Reserve generic Bflow Assistant language for the global assistant.

## Responsive Strategy

- Desktop: dense workspace, visible sidebar, table-first workflows
- Tablet: preserve page anatomy, allow wrapped toolbars, reduce secondary actions
- Mobile: bottom nav, collapsed sidebar, essential columns, secondary controls in menus/sheets, touch-safe controls

## Migration Strategy

1. Phase 1: foundations and shared primitives
2. Phase 2: application shell refinement
3. Phase 3: one reference domain, preferably Catalog or Sales
4. Phase 4+: migrate remaining domains incrementally

Do not create unique design languages per module.
