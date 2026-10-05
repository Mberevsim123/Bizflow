"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useToast } from "@/hooks/use-toast"
import { useOrganizationStore } from "@/stores"
import { analyticsKeys } from "./constants"
import * as api from "./api"
import type {
  AnalyticsQuery,
  CreateDashboardRequest,
  CreateReportRequest,
  CreateScheduleRequest,
  CreateWidgetRequest,
  InventoryAnalyticsQuery,
  ReportFilters,
  ReportFormat,
  UpdateDashboardRequest,
  UpdateReportRequest,
  UpdateScheduleRequest,
  UpdateWidgetRequest,
} from "./types"

type MutationOptions<TData, TVariables> = {
  onSuccess?: (data: TData, variables: TVariables) => void
  onError?: (error: Error, variables: TVariables) => void
}

type UpdateDashboardVariables = { id: string; data: UpdateDashboardRequest }
type AddWidgetVariables = { dashboardId: string; data: CreateWidgetRequest }
type UpdateWidgetVariables = { id: string; data: UpdateWidgetRequest }
type ReorderWidgetsVariables = { dashboardId: string; widgetOrder: string[] }
type UpdateReportVariables = { id: string; data: UpdateReportRequest }
type CreateScheduleVariables = { reportId: string; data: CreateScheduleRequest }
type UpdateScheduleVariables = { id: string; data: UpdateScheduleRequest }
type ExportReportVariables = { id: string; format: ReportFormat }

const STALE_TIME = 1000 * 60 * 3
const SHORT_STALE_TIME = 1000 * 45

function useActiveOrganizationId() {
  return useOrganizationStore((state) => state.currentOrganization?.id ?? "")
}

function invalidateAnalytics(queryClient: ReturnType<typeof useQueryClient>, organizationId: string) {
  queryClient.invalidateQueries({ queryKey: analyticsKeys.tenant(organizationId) })
}

export function useAnalyticsSummary() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.summary(organizationId),
    queryFn: async () => (await api.getSummary()).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useSalesAnalytics(params?: AnalyticsQuery) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.sales(organizationId, params),
    queryFn: async () => (await api.getSalesAnalytics(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useInventoryAnalytics(params?: InventoryAnalyticsQuery) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.inventory(organizationId, params),
    queryFn: async () => (await api.getInventoryAnalytics(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useCustomerAnalytics(params?: AnalyticsQuery) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.customers(organizationId, params),
    queryFn: async () => (await api.getCustomerAnalytics(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useFinancialAnalytics(params?: AnalyticsQuery) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.financial(organizationId, params),
    queryFn: async () => (await api.getFinancialAnalytics(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useKpis(period = "month") {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.kpis(organizationId, period),
    queryFn: async () => (await api.getKpis(period)).data,
    enabled: Boolean(organizationId),
    staleTime: SHORT_STALE_TIME,
  })
}

export function useTrends(metric = "revenue", period = "month") {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.trends(organizationId, metric, period),
    queryFn: async () => (await api.getTrends(metric, period)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useDashboards(params?: { page?: number; page_size?: number }) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.dashboardsList(organizationId, params),
    queryFn: async () => (await api.getDashboards(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useDashboard(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.dashboardDetail(organizationId, id || ""),
    queryFn: async () => (await api.getDashboard(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useReports(filters?: ReportFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.reportsList(organizationId, filters),
    queryFn: async () => (await api.getReports(filters)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useReport(id?: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.reportDetail(organizationId, id || ""),
    queryFn: async () => (await api.getReport(id || "")).data,
    enabled: Boolean(organizationId && id),
    staleTime: STALE_TIME,
  })
}

export function useSchedules(params?: { page?: number; page_size?: number }) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: analyticsKeys.schedules(organizationId, params),
    queryFn: async () => (await api.getSchedules(params)).data,
    enabled: Boolean(organizationId),
    staleTime: STALE_TIME,
  })
}

export function useCreateDashboard(options?: MutationOptions<Awaited<ReturnType<typeof api.createDashboard>>, CreateDashboardRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createDashboard,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Dashboard created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create dashboard", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateDashboard(options?: MutationOptions<Awaited<ReturnType<typeof api.updateDashboard>>, UpdateDashboardVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateDashboard>>, Error, UpdateDashboardVariables>({
    mutationFn: ({ id, data }) => api.updateDashboard(id, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      queryClient.setQueryData(analyticsKeys.dashboardDetail(organizationId, variables.id), data.data)
      toast.success("Dashboard updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update dashboard", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteDashboard(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteDashboard,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Dashboard deleted", "The dashboard was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete dashboard", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useAddWidget(options?: MutationOptions<Awaited<ReturnType<typeof api.addWidget>>, AddWidgetVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.addWidget>>, Error, AddWidgetVariables>({
    mutationFn: ({ dashboardId, data }) => api.addWidget(dashboardId, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Widget added", data.data.title)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to add widget", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateWidget(options?: MutationOptions<Awaited<ReturnType<typeof api.updateWidget>>, UpdateWidgetVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateWidget>>, Error, UpdateWidgetVariables>({
    mutationFn: ({ id, data }) => api.updateWidget(id, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Widget updated", data.data.title)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update widget", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteWidget(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteWidget,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Widget deleted", "The widget was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete widget", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useReorderWidgets(options?: MutationOptions<Awaited<ReturnType<typeof api.reorderWidgets>>, ReorderWidgetsVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.reorderWidgets>>, Error, ReorderWidgetsVariables>({
    mutationFn: ({ dashboardId, widgetOrder }) => api.reorderWidgets(dashboardId, widgetOrder),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Widgets reordered", "Dashboard layout order was updated")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to reorder widgets", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCreateReport(options?: MutationOptions<Awaited<ReturnType<typeof api.createReport>>, CreateReportRequest>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.createReport,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Report created", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create report", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useGenerateReport(options?: MutationOptions<Awaited<ReturnType<typeof api.generateReport>>, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.generateReport,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      queryClient.setQueryData(analyticsKeys.reportDetail(organizationId, variables), data.data)
      toast.success("Report generated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to generate report", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateReport(options?: MutationOptions<Awaited<ReturnType<typeof api.updateReport>>, UpdateReportVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateReport>>, Error, UpdateReportVariables>({
    mutationFn: ({ id, data }) => api.updateReport(id, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      queryClient.setQueryData(analyticsKeys.reportDetail(organizationId, variables.id), data.data)
      toast.success("Report updated", data.data.name)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update report", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteReport(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteReport,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Report deleted", "The report was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete report", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useCreateSchedule(options?: MutationOptions<Awaited<ReturnType<typeof api.createSchedule>>, CreateScheduleVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.createSchedule>>, Error, CreateScheduleVariables>({
    mutationFn: ({ reportId, data }) => api.createSchedule(reportId, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Schedule created", data.data.report_name || "Report schedule")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to create schedule", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useUpdateSchedule(options?: MutationOptions<Awaited<ReturnType<typeof api.updateSchedule>>, UpdateScheduleVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.updateSchedule>>, Error, UpdateScheduleVariables>({
    mutationFn: ({ id, data }) => api.updateSchedule(id, data),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Schedule updated", data.data.report_name || "Report schedule")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to update schedule", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDeleteSchedule(options?: MutationOptions<void, string>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.deleteSchedule,
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Schedule deleted", "The schedule was removed")
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to delete schedule", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useExportReport(options?: MutationOptions<Awaited<ReturnType<typeof api.exportReport>>, ExportReportVariables>) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const { toast } = useToast()
  return useMutation<Awaited<ReturnType<typeof api.exportReport>>, Error, ExportReportVariables>({
    mutationFn: ({ id, format }) => api.exportReport(id, format),
    onSuccess: (data, variables) => {
      invalidateAnalytics(queryClient, organizationId)
      toast.success("Export created", data.data.url || data.data.file_key)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to export report", error)
      options?.onError?.(error, variables)
    },
  })
}

export function useDownloadExport(options?: MutationOptions<Awaited<ReturnType<typeof api.downloadExport>>, string>) {
  const { toast } = useToast()
  return useMutation({
    mutationFn: api.downloadExport,
    onSuccess: (data, variables) => {
      toast.success("Export ready", `${data.data.format.toUpperCase()} file key: ${data.data.file_key}`)
      options?.onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      toast.error("Failed to prepare export download", error)
      options?.onError?.(error, variables)
    },
  })
}
