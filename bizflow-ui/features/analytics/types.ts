import type { PaginatedResponse, PaginationParams } from "@/lib/api-types"

export type AnalyticsPeriod = "today" | "yesterday" | "week" | "month" | "quarter" | "year" | "custom"
export type ReportType = "sales" | "inventory" | "customer" | "financial"
export type ReportStatus = "pending" | "generating" | "completed" | "failed" | "cancelled"
export type ReportFormat = "pdf" | "csv" | "excel" | "json" | "html"
export type ReportFrequency = "daily" | "weekly" | "monthly" | "quarterly" | "yearly"
export type WidgetType = "kpi" | "chart" | "table" | "metric" | "gauge" | "list" | "trend" | "comparison"

export interface SalesAnalytics {
  total_orders: number
  total_revenue: number
  average_order_value: number
  orders_by_status: Record<string, unknown>[]
  top_products: Record<string, unknown>[]
  top_customers: Record<string, unknown>[]
  period_start: string
  period_end: string
}

export interface InventoryAnalytics {
  total_products: number
  total_stock_value: number
  low_stock_items: number
  out_of_stock_items: number
  overstocked_items: number
  stock_turnover_rate: number
  days_of_inventory: number
  top_moving_products: Record<string, unknown>[]
  slow_moving_products: Record<string, unknown>[]
  period_start: string
  period_end: string
}

export interface CustomerAnalytics {
  total_customers: number
  new_customers: number
  active_customers: number
  churned_customers: number
  customer_lifetime_value: number
  average_order_value: number
  customer_segments: Record<string, unknown>[]
  top_customers: Record<string, unknown>[]
  period_start: string
  period_end: string
}

export interface FinancialAnalytics {
  total_revenue: number
  total_expenses: number
  net_profit: number
  profit_margin: number
  accounts_receivable: number
  accounts_payable: number
  revenue_by_month: Record<string, unknown>[]
  expense_by_category: Record<string, unknown>[]
  period_start: string
  period_end: string
}

export interface AnalyticsSummary {
  sales: SalesAnalytics
  inventory: InventoryAnalytics
  customers: CustomerAnalytics
  financial: FinancialAnalytics
  timestamp: string
}

export interface KPI {
  name: string
  value: string
  change: number
  unit: string
  period: string
  trend?: string | null
  target?: string | null
}

export interface TrendPoint {
  period: string
  value: number
  change: number
}

export interface DashboardWidget {
  id: string
  dashboard_id: string
  type: WidgetType
  title: string
  config: Record<string, unknown>
  position: { x: number; y: number }
  size: { width: number; height: number }
  order: number
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  data?: Record<string, unknown> | null
}

export interface AnalyticsDashboard {
  id: string
  organization_id: string
  name: string
  description: string | null
  layout: Record<string, unknown>
  is_default: boolean
  is_active: boolean
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  widgets: DashboardWidget[]
}

export interface AnalyticsReport {
  id: string
  organization_id: string
  name: string
  description: string | null
  type: ReportType
  config: Record<string, unknown>
  status: ReportStatus
  generated_at: string | null
  expires_at: string | null
  data: Record<string, unknown> | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  schedules: ReportSchedule[]
  exports: ReportExport[]
}

export interface ReportSchedule {
  id: string
  report_id: string
  frequency: ReportFrequency
  day_of_week: number | null
  day_of_month: number | null
  time: string | null
  recipients: string[]
  format: ReportFormat
  is_active: boolean
  last_run_at: string | null
  next_run_at: string | null
  metadata?: Record<string, unknown> | null
  created_at: string
  updated_at: string
  report_name?: string | null
}

export interface ReportExport {
  id: string
  report_id: string
  format: ReportFormat
  file_key: string
  file_size: number | null
  url: string | null
  expires_at: string | null
  downloaded_at: string | null
  download_count: number
  metadata?: Record<string, unknown> | null
  created_at: string
}

export type DashboardPage = PaginatedResponse<AnalyticsDashboard>
export type ReportPage = PaginatedResponse<AnalyticsReport>
export type SchedulePage = PaginatedResponse<ReportSchedule>

export interface AnalyticsQuery {
  period?: AnalyticsPeriod
  start_date?: string
  end_date?: string
}

export interface InventoryAnalyticsQuery {
  warehouse_id?: string
}

export interface ReportFilters extends PaginationParams {
  report_type?: ReportType | "all"
  status?: ReportStatus | "all"
  search?: string
}

export interface CreateDashboardRequest {
  name: string
  description?: string
  layout?: Record<string, unknown>
  is_default?: boolean
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export type UpdateDashboardRequest = Partial<CreateDashboardRequest>

export interface CreateWidgetRequest {
  type: WidgetType
  title: string
  config: Record<string, unknown>
  position?: { x: number; y: number }
  size?: { width: number; height: number }
  order?: number
  metadata?: Record<string, unknown>
}

export type UpdateWidgetRequest = Partial<CreateWidgetRequest>

export interface CreateReportRequest {
  name: string
  type: ReportType
  description?: string
  config: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export interface UpdateReportRequest {
  name?: string
  description?: string
  config?: Record<string, unknown>
  metadata?: Record<string, unknown>
}

export interface CreateScheduleRequest {
  frequency: ReportFrequency
  day_of_week?: number
  day_of_month?: number
  time?: string
  recipients: string[]
  format?: ReportFormat
  is_active?: boolean
  metadata?: Record<string, unknown>
}

export type UpdateScheduleRequest = Partial<CreateScheduleRequest>
