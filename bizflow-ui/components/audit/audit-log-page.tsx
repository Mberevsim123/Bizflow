"use client"

import { useMemo, useState } from "react"
import { Activity, Download, Eye, Filter, RotateCcw, Search } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { AUDIT_ACTION_TONES, AUDIT_ACTIONS, AUDIT_ENTITY_TYPES, AUDIT_PERMISSIONS } from "@/features/audit/constants"
import { useAuditLog, useAuditLogs, useExportAuditLogs } from "@/features/audit/hooks"
import type { AuditAction, AuditEntityType, AuditLogFilters } from "@/features/audit/types"

function formatDate(value?: string | null) {
  if (!value) return "Never"
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value))
}

function formatLabel(value?: string | null) {
  if (!value) return "-"
  return value.replaceAll("_", " ").replaceAll(".", " ")
}

export default function AuditPage() {
  const [filters, setFilters] = useState<AuditLogFilters>({ page: 1, page_size: 20 })
  const [selectedLogId, setSelectedLogId] = useState<string | null>(null)
  const logsQuery = useAuditLogs(filters)
  const detailQuery = useAuditLog(selectedLogId)
  const exportMutation = useExportAuditLogs()

  const logs = useMemo(() => logsQuery.data?.items || [], [logsQuery.data?.items])
  const total = logsQuery.data?.total || 0
  const page = logsQuery.data?.page || 1
  const pages = logsQuery.data?.pages || 1

  const visibleStats = useMemo(() => {
    const destructive = logs.filter((log) => ["delete", "reject"].includes(log.action)).length
    const security = logs.filter((log) => ["login", "logout", "system"].includes(log.action) || log.entity_type === "security_event").length
    return { destructive, security }
  }, [logs])

  const updateFilter = <K extends keyof AuditLogFilters>(key: K, value: AuditLogFilters[K]) => {
    setFilters((current) => ({ ...current, [key]: value, page: 1 }))
  }

  return (
    <PermissionGuard
      permission={AUDIT_PERMISSIONS.LOG_READ}
      fallback={
        <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Card>
            <CardHeader>
              <CardTitle>Audit</CardTitle>
              <CardDescription>You do not have permission to view audit logs.</CardDescription>
            </CardHeader>
          </Card>
        </div>
      }
    >
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <Activity className="h-4 w-4" />
              Compliance
            </div>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Audit Logs</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Tenant-scoped activity trail for security review, compliance export, and operational traceability.
            </p>
          </div>
          <PermissionGuard permission={AUDIT_PERMISSIONS.LOG_EXPORT}>
            <Button onClick={() => exportMutation.mutate(filters)} loading={exportMutation.isPending}>
              <Download className="mr-2 h-4 w-4" />
              Export
            </Button>
          </PermissionGuard>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Total Matches</CardDescription>
              <CardTitle className="text-2xl">{total}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Security Events</CardDescription>
              <CardTitle className="text-2xl">{visibleStats.security}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Sensitive Actions</CardDescription>
              <CardTitle className="text-2xl">{visibleStats.destructive}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-xl">
              <Filter className="h-5 w-5" />
              Filters
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-6">
              <Select value={filters.action || "all"} onValueChange={(value) => updateFilter("action", value as AuditAction | "all")}>
                <SelectTrigger><SelectValue placeholder="Action" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All actions</SelectItem>
                  {AUDIT_ACTIONS.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}
                </SelectContent>
              </Select>
              <Select value={filters.entity_type || "all"} onValueChange={(value) => updateFilter("entity_type", value as AuditEntityType | "all")}>
                <SelectTrigger><SelectValue placeholder="Entity" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All entities</SelectItem>
                  {AUDIT_ENTITY_TYPES.map((item) => <SelectItem key={item.value} value={item.value}>{item.label}</SelectItem>)}
                </SelectContent>
              </Select>
              <Input value={filters.entity_id || ""} onChange={(event) => updateFilter("entity_id", event.target.value)} placeholder="Entity ID" />
              <Input value={filters.target_user_id || ""} onChange={(event) => updateFilter("target_user_id", event.target.value)} placeholder="User ID" />
              <Input type="datetime-local" onChange={(event) => updateFilter("start_date", event.target.value ? new Date(event.target.value).toISOString() : undefined)} />
              <Input type="datetime-local" onChange={(event) => updateFilter("end_date", event.target.value ? new Date(event.target.value).toISOString() : undefined)} />
            </div>
            <div className="mt-3 flex justify-end">
              <Button variant="outline" onClick={() => setFilters({ page: 1, page_size: 20 })}>
                <RotateCcw className="mr-2 h-4 w-4" />
                Reset
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-xl">
              <Search className="h-5 w-5" />
              Activity Trail
            </CardTitle>
            <CardDescription>Page {page} of {pages}</CardDescription>
          </CardHeader>
          <CardContent>
            {logsQuery.isLoading ? (
              <div className="space-y-3">
                {Array.from({ length: 6 }).map((_, index) => <Skeleton key={index} className="h-12 w-full" />)}
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Time</TableHead>
                    <TableHead>Action</TableHead>
                    <TableHead>Entity</TableHead>
                    <TableHead>User</TableHead>
                    <TableHead>Source</TableHead>
                    <TableHead className="w-12" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {logs.map((log) => (
                    <TableRow key={log.id}>
                      <TableCell className="whitespace-nowrap">{formatDate(log.timestamp)}</TableCell>
                      <TableCell>
                        <Badge variant={AUDIT_ACTION_TONES[log.action] || "outline"}>{formatLabel(log.action)}</Badge>
                      </TableCell>
                      <TableCell>
                        <div className="font-medium capitalize">{formatLabel(log.entity_type)}</div>
                        <div className="max-w-48 truncate text-xs text-muted-foreground">{log.entity_id || "No entity ID"}</div>
                      </TableCell>
                      <TableCell>
                        <div>{log.user_name || log.user_email || "System"}</div>
                        <div className="max-w-48 truncate text-xs text-muted-foreground">{log.user_id || "-"}</div>
                      </TableCell>
                      <TableCell>{log.ip_address || "-"}</TableCell>
                      <TableCell>
                        <Button variant="ghost" size="icon" onClick={() => setSelectedLogId(log.id)} aria-label="View audit details">
                          <Eye className="h-4 w-4" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                  {!logs.length && (
                    <TableRow>
                      <TableCell colSpan={6} className="h-24 text-center text-muted-foreground">No audit logs found.</TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            )}
            <div className="mt-4 flex items-center justify-between">
              <Button variant="outline" disabled={page <= 1} onClick={() => setFilters((current) => ({ ...current, page: Math.max(1, page - 1) }))}>Previous</Button>
              <span className="text-sm text-muted-foreground">{total} records</span>
              <Button variant="outline" disabled={page >= pages} onClick={() => setFilters((current) => ({ ...current, page: page + 1 }))}>Next</Button>
            </div>
          </CardContent>
        </Card>

        <Dialog open={Boolean(selectedLogId)} onOpenChange={(open) => !open && setSelectedLogId(null)}>
          <DialogContent className="max-w-3xl">
            <DialogHeader>
              <DialogTitle>Audit Log Details</DialogTitle>
              <DialogDescription>{detailQuery.data ? formatDate(detailQuery.data.timestamp) : "Loading record"}</DialogDescription>
            </DialogHeader>
            {detailQuery.data && (
              <div className="max-h-[70vh] space-y-4 overflow-auto">
                <div className="grid gap-3 md:grid-cols-2">
                  <div><p className="text-xs text-muted-foreground">Action</p><p className="font-medium capitalize">{formatLabel(detailQuery.data.action)}</p></div>
                  <div><p className="text-xs text-muted-foreground">Entity</p><p className="font-medium capitalize">{formatLabel(detailQuery.data.entity_type)}</p></div>
                  <div><p className="text-xs text-muted-foreground">User</p><p className="break-all font-medium">{detailQuery.data.user_email || detailQuery.data.user_id || "System"}</p></div>
                  <div><p className="text-xs text-muted-foreground">IP Address</p><p className="font-medium">{detailQuery.data.ip_address || "-"}</p></div>
                </div>
                <div>
                  <p className="mb-2 text-sm font-medium">Field Changes</p>
                  <div className="space-y-2">
                    {detailQuery.data.change_records.map((change) => (
                      <div key={change.id} className="rounded-md border p-3 text-sm">
                        <div className="font-medium">{change.field_name}</div>
                        <div className="mt-1 grid gap-2 md:grid-cols-2">
                          <pre className="overflow-auto rounded bg-muted p-2 text-xs">{change.old_value || "null"}</pre>
                          <pre className="overflow-auto rounded bg-muted p-2 text-xs">{change.new_value || "null"}</pre>
                        </div>
                      </div>
                    ))}
                    {!detailQuery.data.change_records.length && <p className="text-sm text-muted-foreground">No field-level changes recorded.</p>}
                  </div>
                </div>
              </div>
            )}
          </DialogContent>
        </Dialog>
      </div>
    </PermissionGuard>
  )
}
