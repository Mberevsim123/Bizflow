import type { Route } from "next"

// ===== Application Metadata =====
export const APP_NAME = "BizFlow"
export const APP_VERSION = "0.1.0"
export const APP_DESCRIPTION = "Production-grade multi-tenant business management SaaS platform"

// ===== API & WebSocket Endpoints =====
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000"

// ===== Route Definitions (Typed for Next.js) =====
export const ROUTES = {
  // Auth Routes
  HOME: "/",
  LOGIN: "/login",
  REGISTER: "/register",
  FORGOT_PASSWORD: "/forgot-password",
  RESET_PASSWORD: "/reset-password",
  VERIFY_EMAIL: "/verify-email",
  VERIFY_PHONE: "/verify-phone",

  // Core Platform
  DASHBOARD: "/dashboard",
  PROFILE: "/settings/profile",
  SETTINGS: "/settings",

  // Business Modules
  ORGANIZATION: "/organization",
  ACCESS: "/access",
  CATALOG: "/catalog",
  INVENTORY: "/inventory",
  CRM: "/crm",
  SALES: "/sales",
  PURCHASING: "/purchasing",
  FINANCE: "/finance",
  BILLING: "/billing",
  AI: "/ai",
  ANALYTICS: "/analytics",
  AUDIT: "/audit",
  INTEGRATIONS: "/integrations",
} as const satisfies Record<string, Route>

// ===== Pagination & Table Controls =====
export const DEFAULT_PAGE_SIZE = 20
export const MAX_PAGE_SIZE = 100
export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]

// ===== UI Timing & Delays =====
export const TOAST_DURATION = 5000
export const TOAST_DURATION_SHORT = 2000
export const TOAST_DURATION_LONG = 10000

export const SEARCH_DEBOUNCE_DELAY = 300
export const FORM_DEBOUNCE_DELAY = 500

// ===== Status Color & Styling Mappings =====
export const STATUS_COLORS: Record<string, string> = {
  // Order & Document Status
  draft: "bg-gray-100 text-gray-700 border-gray-200",
  pending: "bg-yellow-50 text-yellow-700 border-yellow-200",
  confirmed: "bg-blue-50 text-blue-700 border-blue-200",
  processing: "bg-indigo-50 text-indigo-700 border-indigo-200",
  shipped: "bg-purple-50 text-purple-700 border-purple-200",
  delivered: "bg-green-50 text-green-700 border-green-200",
  cancelled: "bg-red-50 text-red-700 border-red-200",
  returned: "bg-orange-50 text-orange-700 border-orange-200",

  // Financial & Invoice Status
  sent: "bg-blue-50 text-blue-700 border-blue-200",
  paid: "bg-green-50 text-green-700 border-green-200",
  partially_paid: "bg-yellow-50 text-yellow-700 border-yellow-200",
  overdue: "bg-red-50 text-red-700 border-red-200",
  refunded: "bg-gray-50 text-gray-700 border-gray-200",

  // Entity & Customer Status
  active: "bg-green-50 text-green-700 border-green-200",
  inactive: "bg-gray-50 text-gray-700 border-gray-200",
  lead: "bg-blue-50 text-blue-700 border-blue-200",
  prospect: "bg-yellow-50 text-yellow-700 border-yellow-200",
  churned: "bg-red-50 text-red-700 border-red-200",

  // Inventory Stock Status
  in_stock: "bg-green-50 text-green-700 border-green-200",
  low_stock: "bg-yellow-50 text-yellow-700 border-yellow-200",
  out_of_stock: "bg-red-50 text-red-700 border-red-200",
  discontinued: "bg-gray-50 text-gray-700 border-gray-200",

  // Subscription States
  active_subscription: "bg-green-50 text-green-700 border-green-200",
  trialing: "bg-blue-50 text-blue-700 border-blue-200",
  past_due: "bg-yellow-50 text-yellow-700 border-yellow-200",
  cancelled_subscription: "bg-gray-50 text-gray-700 border-gray-200",
  unpaid: "bg-red-50 text-red-700 border-red-200",
  paused: "bg-orange-50 text-orange-700 border-orange-200",
  expired: "bg-gray-50 text-gray-700 border-gray-200",
}

export const STATUS_ICONS: Record<string, string> = {
  draft: "📄",
  pending: "⏳",
  confirmed: "✅",
  processing: "🔄",
  shipped: "📦",
  delivered: "📬",
  cancelled: "❌",
  paid: "💰",
  overdue: "⚠️",
  active: "🟢",
  inactive: "⚪",
  low_stock: "🟡",
  out_of_stock: "🔴",
}

/**
 * Safely constructs dynamic routes with query parameters for Next.js Typed Routes
 */
export function createUrlWithParams<T extends string>(
  baseRoute: T,
  params: Record<string, string | number | boolean | undefined | null> | URLSearchParams
): Route {
  const searchParams =
    params instanceof URLSearchParams
      ? params.toString()
      : new URLSearchParams(
          Object.entries(params)
            .filter((entry) => entry[1] !== undefined && entry[1] !== null)
            .map(([k, v]) => [k, String(v)])
        ).toString()

  return (searchParams ? `${baseRoute}?${searchParams}` : baseRoute) as Route
}
