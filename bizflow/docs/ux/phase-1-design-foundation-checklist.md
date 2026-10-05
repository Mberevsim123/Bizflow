# Phase 1 Design Foundation Checklist

Phase 1 standardizes the BizFlow frontend foundation without redesigning backend behavior or rewriting modules.

## Prompt Requirements

- **Design tokens:** Added enterprise surface, radius, border, control-height, table-density, and typography refinements in `bizflow-ui/app/globals.css`.
- **Typography:** Removed negative letter spacing in global text utilities and established restrained enterprise type sizing.
- **Spacing:** Added page, toolbar, section, metric, and table-surface utilities.
- **Buttons:** Standardized `components/ui/button.tsx` around compact enterprise control heights.
- **Inputs:** Standardized `components/ui/input.tsx` and `components/ui/textarea.tsx`.
- **Badges:** Standardized `components/ui/badge.tsx` for compact status treatment.
- **Dialogs:** Refined `components/ui/dialog.tsx` for calmer overlays, restrained radius, and less motion.
- **Sheets:** Added shadcn/Radix-compatible `components/ui/sheet.tsx`.
- **Dropdowns:** Refined `components/ui/dropdown-menu.tsx` to reduce decorative motion and heavy shadows.
- **Tooltips:** Refined `components/ui/tooltip.tsx` to match enterprise popover styling.
- **Loading states:** Added shared `EnterpriseLoading` in `components/shared/enterprise-ui.tsx`.
- **Empty states:** Added shared `EnterpriseEmptyState` in `components/shared/enterprise-ui.tsx`.
- **Page containers:** Added `EnterprisePage`, `EnterprisePageHeader`, `EnterpriseToolbar`, `EnterpriseSection`, `EnterpriseTableSurface`, and shared metric/status primitives.

## Adopted in Live Modules

- Inventory helper layer now uses shared enterprise primitives.
- Finance helper layer now uses shared enterprise primitives.
- Base table component now defaults to denser enterprise table treatment.

## Phase 1 Boundary

Phase 1 does not fully redesign any domain. It establishes the foundation and proves adoption in two core domains. Domain-by-domain redesign belongs to Phase 3 and Phase 4+ after the shell pass in Phase 2.
