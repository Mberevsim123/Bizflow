"use client"

import { useMemo, useState } from "react"
import { CalendarClock, Plus, Trash2 } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { ANALYTICS_PERMISSIONS, REPORT_FORMATS, REPORT_FREQUENCIES } from "@/features/analytics/constants"
import { useCreateSchedule, useDeleteSchedule, useReports, useSchedules, useUpdateSchedule } from "@/features/analytics/hooks"
import type { ReportFormat, ReportFrequency } from "@/features/analytics/types"
import { cn } from "@/lib/utils"
import { AnalyticsEmptyState, AnalyticsLoading, AnalyticsPageHeader, AnalyticsSectionCard, formatDate } from "./analytics-ui"

type ScheduleFormState = {
  reportId: string
  frequency: ReportFrequency
  recipients: string
  format: ReportFormat
  day_of_week: string
  day_of_month: string
  time: string
  is_active: boolean
}

export function AnalyticsScheduleList({ className }: { className?: string }) {
  const schedules = useSchedules({ page: 1, page_size: 50 })
  const reports = useReports({ page: 1, page_size: 100 })
  const createSchedule = useCreateSchedule({ onSuccess: () => setOpen(false) })
  const updateSchedule = useUpdateSchedule()
  const deleteSchedule = useDeleteSchedule()
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState<ScheduleFormState>({
    reportId: "",
    frequency: "monthly",
    recipients: "",
    format: "pdf",
    day_of_week: "1",
    day_of_month: "1",
    time: "09:00",
    is_active: true,
  })

  const reportOptions = useMemo(() => reports.data?.items || [], [reports.data?.items])

  function submitSchedule() {
    const recipients = form.recipients.split(",").map((item) => item.trim()).filter(Boolean)
    createSchedule.mutate({
      reportId: form.reportId,
      data: {
        frequency: form.frequency,
        recipients,
        format: form.format,
        time: form.time || undefined,
        day_of_week: form.frequency === "weekly" ? Number(form.day_of_week) : undefined,
        day_of_month: ["monthly", "quarterly", "yearly"].includes(form.frequency) ? Number(form.day_of_month) : undefined,
        is_active: form.is_active,
      },
    })
  }

  if (schedules.isLoading || reports.isLoading) return <AnalyticsLoading />

  const items = schedules.data?.items || []

  return (
    <div className={cn("space-y-6", className)}>
      <AnalyticsPageHeader
        title="Report Schedules"
        description="Automate analytics report delivery with backend schedule rules and export formats."
        icon={CalendarClock}
        actions={
          <PermissionGuard permission={ANALYTICS_PERMISSIONS.SCHEDULE_CREATE}>
            <Button onClick={() => setOpen(true)} disabled={!reportOptions.length}>
              <Plus className="mr-2 h-4 w-4" />
              New Schedule
            </Button>
          </PermissionGuard>
        }
      />

      <AnalyticsSectionCard title="Schedules" description={`${schedules.data?.total || 0} configured schedules.`}>
        {!items.length ? (
          <AnalyticsEmptyState title="No schedules configured" description="Create a report first, then schedule recurring delivery." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Report</TableHead>
                <TableHead>Frequency</TableHead>
                <TableHead>Recipients</TableHead>
                <TableHead>Next Run</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((schedule) => (
                <TableRow key={schedule.id}>
                  <TableCell className="font-medium">{schedule.report_name || schedule.report_id}</TableCell>
                  <TableCell className="capitalize">{schedule.frequency}</TableCell>
                  <TableCell>{schedule.recipients.join(", ")}</TableCell>
                  <TableCell>{formatDate(schedule.next_run_at)}</TableCell>
                  <TableCell>
                    <Switch
                      checked={schedule.is_active}
                      onCheckedChange={(checked) => updateSchedule.mutate({ id: schedule.id, data: { is_active: checked } })}
                      disabled={updateSchedule.isPending}
                    />
                  </TableCell>
                  <TableCell>
                    <div className="flex justify-end">
                      <PermissionGuard permission={ANALYTICS_PERMISSIONS.SCHEDULE_DELETE}>
                        <Button variant="ghost" size="icon" onClick={() => deleteSchedule.mutate(schedule.id)} aria-label="Delete schedule">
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
            <DialogTitle>New schedule</DialogTitle>
            <DialogDescription>Schedule fields match backend validation for each frequency.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Report</Label>
              <Select value={form.reportId} onValueChange={(value) => setForm((state) => ({ ...state, reportId: value }))}>
                <SelectTrigger><SelectValue placeholder="Select report" /></SelectTrigger>
                <SelectContent>
                  {reportOptions.map((report) => (
                    <SelectItem key={report.id} value={report.id}>{report.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-2">
                <Label>Frequency</Label>
                <Select value={form.frequency} onValueChange={(value) => setForm((state) => ({ ...state, frequency: value as ReportFrequency }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {REPORT_FREQUENCIES.map((frequency) => (
                      <SelectItem key={frequency.value} value={frequency.value}>{frequency.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Format</Label>
                <Select value={form.format} onValueChange={(value) => setForm((state) => ({ ...state, format: value as ReportFormat }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {REPORT_FORMATS.map((format) => (
                      <SelectItem key={format.value} value={format.value}>{format.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-2">
                <Label>Day of week</Label>
                <Input type="number" min={0} max={6} value={form.day_of_week} onChange={(event) => setForm((state) => ({ ...state, day_of_week: event.target.value }))} disabled={form.frequency !== "weekly"} />
              </div>
              <div className="space-y-2">
                <Label>Day of month</Label>
                <Input type="number" min={1} max={31} value={form.day_of_month} onChange={(event) => setForm((state) => ({ ...state, day_of_month: event.target.value }))} disabled={!["monthly", "quarterly", "yearly"].includes(form.frequency)} />
              </div>
              <div className="space-y-2">
                <Label>Time</Label>
                <Input type="time" value={form.time} onChange={(event) => setForm((state) => ({ ...state, time: event.target.value }))} />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Recipients</Label>
              <Input placeholder="finance@example.com, owner@example.com" value={form.recipients} onChange={(event) => setForm((state) => ({ ...state, recipients: event.target.value }))} />
            </div>
            <div className="flex items-center justify-between rounded-md border p-3">
              <Label>Active</Label>
              <Switch checked={form.is_active} onCheckedChange={(checked) => setForm((state) => ({ ...state, is_active: checked }))} />
            </div>
            <Button className="w-full" onClick={submitSchedule} disabled={!form.reportId || !form.recipients || createSchedule.isPending}>
              Create Schedule
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}
