import type { Route } from "next"
import type { AnalyticsPeriod, ReportFormat, ReportFrequency, ReportStatus, ReportType, WidgetType } from "./types"

const analyticsRoute = (path: string) => path as Route

export const ANALYTICS_ROUTES = {
  DASHBOARD: analyticsRoute("/analytics"),
  DASHBOARDS: analyticsRoute("/analytics/dashboards"),
  REPORTS: analyticsRoute("/analytics/reports"),
  SCHEDULES: analyticsRoute("/analytics/schedules"),
} as const

export const ANALYTICS_PERMISSIONS = {
  DATA_READ: "analytics.data.read",
  DASHBOARD_CREATE: "analytics.dashboard.create",
  DASHBOARD_READ: "analytics.dashboard.read",
  DASHBOARD_UPDATE: "analytics.dashboard.update",
  DASHBOARD_DELETE: "analytics.dashboard.delete",
  WIDGET_CREATE: "analytics.widget.create",
  WIDGET_UPDATE: "analytics.widget.update",
  WIDGET_DELETE: "analytics.widget.delete",
  REPORT_CREATE: "analytics.report.create",
  REPORT_READ: "analytics.report.read",
  REPORT_UPDATE: "analytics.report.update",
  REPORT_DELETE: "analytics.report.delete",
  REPORT_GENERATE: "analytics.report.generate",
  REPORT_EXPORT: "analytics.report.export",
  SCHEDULE_CREATE: "analytics.schedule.create",
  SCHEDULE_READ: "analytics.schedule.read",
  SCHEDULE_UPDATE: "analytics.schedule.update",
  SCHEDULE_DELETE: "analytics.schedule.delete",
} as const

export const ANALYTICS_PERIODS: { value: AnalyticsPeriod; label: string }[] = [
  { value: "today", label: "Today" },
  { value: "yesterday", label: "Yesterday" },
  { value: "week", label: "This Week" },
  { value: "month", label: "This Month" },
  { value: "quarter", label: "This Quarter" },
  { value: "year", label: "This Year" },
]

export const REPORT_TYPES: { value: ReportType; label: string }[] = [
  { value: "sales", label: "Sales" },
  { value: "inventory", label: "Inventory" },
  { value: "customer", label: "Customer" },
  { value: "financial", label: "Financial" },
]

export const REPORT_STATUSES: { value: ReportStatus; label: string }[] = [
  { value: "pending", label: "Pending" },
  { value: "generating", label: "Generating" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
  { value: "cancelled", label: "Cancelled" },
]

export const REPORT_FORMATS: { value: ReportFormat; label: string }[] = [
  { value: "pdf", label: "PDF" },
  { value: "csv", label: "CSV" },
  { value: "excel", label: "Excel" },
  { value: "json", label: "JSON" },
  { value: "html", label: "HTML" },
]

export const REPORT_FREQUENCIES: { value: ReportFrequency; label: string }[] = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
  { value: "quarterly", label: "Quarterly" },
  { value: "yearly", label: "Yearly" },
]

export const WIDGET_TYPES: { value: WidgetType; label: string }[] = [
  { value: "kpi", label: "KPI" },
  { value: "chart", label: "Chart" },
  { value: "table", label: "Table" },
  { value: "metric", label: "Metric" },
  { value: "gauge", label: "Gauge" },
  { value: "list", label: "List" },
  { value: "trend", label: "Trend" },
  { value: "comparison", label: "Comparison" },
]

export const analyticsKeys = {
  all: ["analytics"] as const,
  tenant: (organizationId: string | null | undefined) => [...analyticsKeys.all, organizationId || "no-org"] as const,
  summary: (organizationId: string | null | undefined) => [...analyticsKeys.tenant(organizationId), "summary"] as const,
  sales: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.tenant(organizationId), "sales", params || {}] as const,
  inventory: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.tenant(organizationId), "inventory", params || {}] as const,
  customers: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.tenant(organizationId), "customers", params || {}] as const,
  financial: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.tenant(organizationId), "financial", params || {}] as const,
  kpis: (organizationId: string | null | undefined, period?: string) => [...analyticsKeys.tenant(organizationId), "kpis", period || "month"] as const,
  trends: (organizationId: string | null | undefined, metric?: string, period?: string) =>
    [...analyticsKeys.tenant(organizationId), "trends", metric || "revenue", period || "month"] as const,
  dashboards: (organizationId: string | null | undefined) => [...analyticsKeys.tenant(organizationId), "dashboards"] as const,
  dashboardsList: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.dashboards(organizationId), "list", params || {}] as const,
  dashboardDetail: (organizationId: string | null | undefined, id: string) => [...analyticsKeys.dashboards(organizationId), "detail", id] as const,
  reports: (organizationId: string | null | undefined) => [...analyticsKeys.tenant(organizationId), "reports"] as const,
  reportsList: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.reports(organizationId), "list", params || {}] as const,
  reportDetail: (organizationId: string | null | undefined, id: string) => [...analyticsKeys.reports(organizationId), "detail", id] as const,
  schedules: (organizationId: string | null | undefined, params?: object) => [...analyticsKeys.tenant(organizationId), "schedules", params || {}] as const,
}

export const STATUS_TONES: Record<string, string> = {
  pending: "border-sky-200 bg-sky-50 text-sky-700",
  generating: "border-indigo-200 bg-indigo-50 text-indigo-700",
  completed: "border-emerald-200 bg-emerald-50 text-emerald-700",
  failed: "border-rose-200 bg-rose-50 text-rose-700",
  cancelled: "border-zinc-200 bg-zinc-50 text-zinc-600",
}
