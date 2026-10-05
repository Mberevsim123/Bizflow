"use client"

import { useState } from "react"
import { Download, FileText, Pencil, Play, Plus, RefreshCw, Trash2 } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { ANALYTICS_PERIODS, ANALYTICS_PERMISSIONS, REPORT_FORMATS, REPORT_STATUSES, REPORT_TYPES } from "@/features/analytics/constants"
import { useCreateReport, useDeleteReport, useDownloadExport, useExportReport, useGenerateReport, useReports, useUpdateReport } from "@/features/analytics/hooks"
import type { AnalyticsPeriod, AnalyticsReport, ReportExport, ReportFormat, ReportStatus, ReportType } from "@/features/analytics/types"
import { cn } from "@/lib/utils"
import { AnalyticsEmptyState, AnalyticsLoading, AnalyticsPageHeader, AnalyticsSectionCard, AnalyticsStatusBadge, formatDate } from "./analytics-ui"

type ReportFormState = {
  name: string
  description: string
  type: ReportType
  period: AnalyticsPeriod
}

export function AnalyticsReportList({ className }: { className?: string }) {
  const [filters, setFilters] = useState<{ report_type: ReportType | "all"; status: ReportStatus | "all"; search: string }>({
    report_type: "all",
    status: "all",
    search: "",
  })
  const [open, setOpen] = useState(false)
  const [exporting, setExporting] = useState<{ id: string; format: ReportFormat } | null>(null)
  const [latestExport, setLatestExport] = useState<ReportExport | null>(null)
  const [editing, setEditing] = useState<AnalyticsReport | null>(null)
  const [form, setForm] = useState<ReportFormState>({ name: "", description: "", type: "sales", period: "month" })
  const reports = useReports({ page: 1, page_size: 50, ...filters })
  const createReport = useCreateReport({ onSuccess: () => setOpen(false) })
  const updateReport = useUpdateReport({ onSuccess: () => setOpen(false) })
  const generateReport = useGenerateReport()
  const deleteReport = useDeleteReport()
  const exportReport = useExportReport({
    onSuccess: (data) => {
      setLatestExport(data.data)
      setExporting(null)
    },
  })
  const downloadExport = useDownloadExport()

  function submitReport() {
    if (editing) {
      updateReport.mutate({
        id: editing.id,
        data: {
          name: form.name,
          description: form.description || undefined,
          config: { ...editing.config, period: form.period },
        },
      })
      return
    }

    createReport.mutate({
      name: form.name,
      description: form.description || undefined,
      type: form.type,
      config: { period: form.period },
    })
  }

  function openCreateReport() {
    setEditing(null)
    setForm({ name: "", description: "", type: "sales", period: "month" })
    setOpen(true)
  }

  function openEditReport(report: AnalyticsReport) {
    const period = typeof report.config.period === "string" ? report.config.period as AnalyticsPeriod : "month"
    setEditing(report)
    setForm({
      name: report.name,
      description: report.description || "",
      type: report.type,
      period,
    })
    setOpen(true)
  }

  if (reports.isLoading) return <AnalyticsLoading />

  const items = reports.data?.items || []

  return (
    <div className={cn("space-y-6", className)}>
      <AnalyticsPageHeader
        title="Analytics Reports"
        description="Create report definitions, trigger generation, and export completed outputs from backend report endpoints."
        icon={FileText}
        actions={
          <PermissionGuard permission={ANALYTICS_PERMISSIONS.REPORT_CREATE}>
            <Button onClick={openCreateReport}>
              <Plus className="mr-2 h-4 w-4" />
              New Report
            </Button>
          </PermissionGuard>
        }
      />

      <AnalyticsSectionCard title="Filters" description="Query reports by backend-supported filters.">
        <div className="grid gap-3 md:grid-cols-3">
          <Input placeholder="Search reports" value={filters.search} onChange={(event) => setFilters((state) => ({ ...state, search: event.target.value }))} />
          <Select value={filters.report_type} onValueChange={(value) => setFilters((state) => ({ ...state, report_type: value as ReportType | "all" }))}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All report types</SelectItem>
              {REPORT_TYPES.map((type) => (
                <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={filters.status} onValueChange={(value) => setFilters((state) => ({ ...state, status: value as ReportStatus | "all" }))}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              {REPORT_STATUSES.map((status) => (
                <SelectItem key={status.value} value={status.value}>{status.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </AnalyticsSectionCard>

      <AnalyticsSectionCard title="Report Library" description={`${reports.data?.total || 0} reports in this tenant context.`}>
        {!items.length ? (
          <AnalyticsEmptyState title="No reports found" description="Create a report definition, then generate it when the data is needed." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Generated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((report) => (
                <TableRow key={report.id}>
                  <TableCell>
                    <div className="font-medium">{report.name}</div>
                    <div className="text-xs text-muted-foreground">{report.description || "No description"}</div>
                  </TableCell>
                  <TableCell className="capitalize">{report.type}</TableCell>
                  <TableCell><AnalyticsStatusBadge status={report.status} /></TableCell>
                  <TableCell>{formatDate(report.generated_at)}</TableCell>
                  <TableCell>
                    <div className="flex justify-end gap-1">
                      <PermissionGuard permission={ANALYTICS_PERMISSIONS.REPORT_GENERATE}>
                        <Button variant="ghost" size="icon" onClick={() => generateReport.mutate(report.id)} aria-label="Generate report">
                          {generateReport.isPending ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                        </Button>
                      </PermissionGuard>
                      <PermissionGuard permission={ANALYTICS_PERMISSIONS.REPORT_EXPORT}>
                        <Button variant="ghost" size="icon" onClick={() => setExporting({ id: report.id, format: "pdf" })} aria-label="Export report">
                          <Download className="h-4 w-4" />
                        </Button>
                      </PermissionGuard>
                      <PermissionGuard permission={ANALYTICS_PERMISSIONS.REPORT_UPDATE}>
                        <Button variant="ghost" size="icon" onClick={() => openEditReport(report)} aria-label="Edit report">
                          <Pencil className="h-4 w-4" />
                        </Button>
                      </PermissionGuard>
                      <PermissionGuard permission={ANALYTICS_PERMISSIONS.REPORT_DELETE}>
                        <Button variant="ghost" size="icon" onClick={() => deleteReport.mutate(report.id)} aria-label="Delete report">
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </PermissionGuard>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </AnalyticsSectionCard>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? "Edit report" : "New report"}</DialogTitle>
            <DialogDescription>Report config is generated from the selected analytics period.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Name</Label>
              <Input value={form.name} onChange={(event) => setForm((state) => ({ ...state, name: event.target.value }))} />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea value={form.description} onChange={(event) => setForm((state) => ({ ...state, description: event.target.value }))} />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-2">
                <Label>Type</Label>
                <Select
                  value={form.type}
                  onValueChange={(value) => setForm((state) => ({ ...state, type: value as ReportType }))}
                  disabled={Boolean(editing)}
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {REPORT_TYPES.map((type) => (
                      <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Period</Label>
                <Select value={form.period} onValueChange={(value) => setForm((state) => ({ ...state, period: value as AnalyticsPeriod }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {ANALYTICS_PERIODS.map((period) => (
                      <SelectItem key={period.value} value={period.value}>{period.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <Button className="w-full" onClick={submitReport} disabled={!form.name || createReport.isPending || updateReport.isPending}>
              {editing ? "Save Report" : "Create Report"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={Boolean(exporting)} onOpenChange={(next) => !next && setExporting(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Export report</DialogTitle>
            <DialogDescription>Select a backend-supported export format.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <Select value={exporting?.format || "pdf"} onValueChange={(value) => setExporting((state) => state ? { ...state, format: value as ReportFormat } : state)}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                {REPORT_FORMATS.map((format) => (
                  <SelectItem key={format.value} value={format.value}>{format.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button className="w-full" onClick={() => exporting && exportReport.mutate(exporting)} disabled={!exporting || exportReport.isPending}>
              Export
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={Boolean(latestExport)} onOpenChange={(next) => !next && setLatestExport(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Export created</DialogTitle>
            <DialogDescription>Use the download endpoint to prepare the generated file.</DialogDescription>
          </DialogHeader>
          {latestExport ? (
            <div className="space-y-4">
              <div className="rounded-md border p-3 text-sm">
                <div className="font-medium">{latestExport.format.toUpperCase()} export</div>
                <div className="mt-1 break-all text-muted-foreground">{latestExport.url || latestExport.file_key}</div>
              </div>
              <Button className="w-full" onClick={() => downloadExport.mutate(latestExport.id)} disabled={downloadExport.isPending}>
                Prepare Download
              </Button>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>
    </div>
  )
}
