import { apiClient } from "@/lib/api-client"
import type { APIResponse } from "@/lib/api-types"
import type {
  AnalyticsQuery,
  AnalyticsSummary,
  CreateDashboardRequest,
  CreateReportRequest,
  CreateScheduleRequest,
  CreateWidgetRequest,
  CustomerAnalytics,
  DashboardPage,
  AnalyticsDashboard,
  FinancialAnalytics,
  InventoryAnalytics,
  InventoryAnalyticsQuery,
  KPI,
  ReportExport,
  ReportFilters,
  ReportFormat,
  ReportPage,
  AnalyticsReport,
  ReportSchedule,
  SalesAnalytics,
  SchedulePage,
  TrendPoint,
  UpdateDashboardRequest,
  UpdateReportRequest,
  UpdateScheduleRequest,
  UpdateWidgetRequest,
  DashboardWidget,
} from "./types"

const BASE_PATH = "/analytics"

function compactParams(params?: object) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== "all")
  )
}

export async function getSummary(): Promise<APIResponse<AnalyticsSummary>> {
  const response = await apiClient.get(`${BASE_PATH}/summary`)
  return response.data
}

export async function getSalesAnalytics(params?: AnalyticsQuery): Promise<APIResponse<SalesAnalytics>> {
  const response = await apiClient.get(`${BASE_PATH}/sales`, { params: compactParams(params) })
  return response.data
}

export async function getInventoryAnalytics(params?: InventoryAnalyticsQuery): Promise<APIResponse<InventoryAnalytics>> {
  const response = await apiClient.get(`${BASE_PATH}/inventory`, { params: compactParams(params) })
  return response.data
}

export async function getCustomerAnalytics(params?: AnalyticsQuery): Promise<APIResponse<CustomerAnalytics>> {
  const response = await apiClient.get(`${BASE_PATH}/customers`, { params: compactParams(params) })
  return response.data
}

export async function getFinancialAnalytics(params?: AnalyticsQuery): Promise<APIResponse<FinancialAnalytics>> {
  const response = await apiClient.get(`${BASE_PATH}/financial`, { params: compactParams(params) })
  return response.data
}

export async function getKpis(period = "month"): Promise<APIResponse<KPI[]>> {
  const response = await apiClient.get(`${BASE_PATH}/kpis`, { params: { period } })
  return response.data
}

export async function getTrends(metric = "revenue", period = "month"): Promise<APIResponse<TrendPoint[]>> {
  const response = await apiClient.get(`${BASE_PATH}/trends`, { params: { metric, period } })
  return response.data
}

export async function createDashboard(data: CreateDashboardRequest): Promise<APIResponse<AnalyticsDashboard>> {
  const response = await apiClient.post(`${BASE_PATH}/dashboards`, data)
  return response.data
}

export async function getDashboards(params?: { page?: number; page_size?: number }): Promise<APIResponse<DashboardPage>> {
  const response = await apiClient.get(`${BASE_PATH}/dashboards`, { params: compactParams(params) })
  return response.data
}

export async function getDashboard(id: string): Promise<APIResponse<AnalyticsDashboard>> {
  const response = await apiClient.get(`${BASE_PATH}/dashboards/${id}`)
  return response.data
}

export async function updateDashboard(id: string, data: UpdateDashboardRequest): Promise<APIResponse<AnalyticsDashboard>> {
  const response = await apiClient.patch(`${BASE_PATH}/dashboards/${id}`, data)
  return response.data
}

export async function deleteDashboard(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/dashboards/${id}`)
}

export async function addWidget(dashboardId: string, data: CreateWidgetRequest): Promise<APIResponse<DashboardWidget>> {
  const response = await apiClient.post(`${BASE_PATH}/dashboards/${dashboardId}/widgets`, data)
  return response.data
}

export async function updateWidget(id: string, data: UpdateWidgetRequest): Promise<APIResponse<DashboardWidget>> {
  const response = await apiClient.patch(`${BASE_PATH}/widgets/${id}`, data)
  return response.data
}

export async function deleteWidget(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/widgets/${id}`)
}

export async function reorderWidgets(dashboardId: string, widgetOrder: string[]): Promise<APIResponse<{ message: string }>> {
  const response = await apiClient.post(`${BASE_PATH}/dashboards/${dashboardId}/widgets/reorder`, widgetOrder)
  return response.data
}

export async function createReport(data: CreateReportRequest): Promise<APIResponse<AnalyticsReport>> {
  const response = await apiClient.post(`${BASE_PATH}/reports`, data)
  return response.data
}

export async function getReports(filters?: ReportFilters): Promise<APIResponse<ReportPage>> {
  const response = await apiClient.get(`${BASE_PATH}/reports`, { params: compactParams(filters) })
  return response.data
}

export async function getReport(id: string): Promise<APIResponse<AnalyticsReport>> {
  const response = await apiClient.get(`${BASE_PATH}/reports/${id}`)
  return response.data
}

export async function generateReport(id: string): Promise<APIResponse<AnalyticsReport>> {
  const response = await apiClient.post(`${BASE_PATH}/reports/${id}/generate`, {})
  return response.data
}

export async function updateReport(id: string, data: UpdateReportRequest): Promise<APIResponse<AnalyticsReport>> {
  const response = await apiClient.patch(`${BASE_PATH}/reports/${id}`, data)
  return response.data
}

export async function deleteReport(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/reports/${id}`)
}

export async function createSchedule(reportId: string, data: CreateScheduleRequest): Promise<APIResponse<ReportSchedule>> {
  const response = await apiClient.post(`${BASE_PATH}/reports/${reportId}/schedules`, data)
  return response.data
}

export async function getSchedules(params?: { page?: number; page_size?: number }): Promise<APIResponse<SchedulePage>> {
  const response = await apiClient.get(`${BASE_PATH}/schedules`, { params: compactParams(params) })
  return response.data
}

export async function updateSchedule(id: string, data: UpdateScheduleRequest): Promise<APIResponse<ReportSchedule>> {
  const response = await apiClient.patch(`${BASE_PATH}/schedules/${id}`, data)
  return response.data
}

export async function deleteSchedule(id: string): Promise<void> {
  await apiClient.delete(`${BASE_PATH}/schedules/${id}`)
}

export async function exportReport(id: string, format: ReportFormat): Promise<APIResponse<ReportExport>> {
  const response = await apiClient.post(`${BASE_PATH}/reports/${id}/export`, null, { params: { format } })
  return response.data
}

export async function downloadExport(id: string): Promise<APIResponse<{ file_key: string; format: ReportFormat }>> {
  const response = await apiClient.get(`${BASE_PATH}/exports/${id}/download`)
  return response.data
}
