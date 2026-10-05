"use client"

import { useMemo, useState } from "react"
import { ArrowDown, ArrowUp, BarChart3, LayoutDashboard, Pencil, Plus, Trash2 } from "lucide-react"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { ANALYTICS_PERMISSIONS, WIDGET_TYPES } from "@/features/analytics/constants"
import { useAddWidget, useCreateDashboard, useDashboards, useDeleteDashboard, useDeleteWidget, useReorderWidgets, useUpdateDashboard, useUpdateWidget } from "@/features/analytics/hooks"
import type { AnalyticsDashboard, DashboardWidget, WidgetType } from "@/features/analytics/types"
import { cn } from "@/lib/utils"
import { AnalyticsEmptyState, AnalyticsLoading, AnalyticsPageHeader, formatDate } from "./analytics-ui"

type DashboardFormState = {
  name: string
  description: string
  is_default: boolean
  is_active: boolean
}

type WidgetFormState = {
  dashboardId: string
  title: string
  type: WidgetType
}

const dashboardDefaults: DashboardFormState = {
  name: "",
  description: "",
  is_default: false,
  is_active: true,
}

export function AnalyticsDashboardList({ className }: { className?: string }) {
  const dashboards = useDashboards({ page: 1, page_size: 50 })
  const createDashboard = useCreateDashboard({ onSuccess: () => setDashboardOpen(false) })
  const updateDashboard = useUpdateDashboard({ onSuccess: () => setDashboardOpen(false) })
  const deleteDashboard = useDeleteDashboard()
  const addWidget = useAddWidget({ onSuccess: () => setWidgetOpen(false) })
  const updateWidget = useUpdateWidget({ onSuccess: () => setWidgetOpen(false) })
  const deleteWidget = useDeleteWidget()
  const reorderWidgets = useReorderWidgets()
  const [dashboardOpen, setDashboardOpen] = useState(false)
  const [widgetOpen, setWidgetOpen] = useState(false)
  const [editing, setEditing] = useState<AnalyticsDashboard | null>(null)
  const [editingWidget, setEditingWidget] = useState<DashboardWidget | null>(null)
  const [dashboardForm, setDashboardForm] = useState<DashboardFormState>(dashboardDefaults)
  const [widgetForm, setWidgetForm] = useState<WidgetFormState>({ dashboardId: "", title: "", type: "kpi" })

  const items = useMemo(() => dashboards.data?.items || [], [dashboards.data?.items])
  const defaultDashboard = useMemo(() => items.find((item) => item.is_default) || items[0], [items])

  function openCreateDashboard() {
    setEditing(null)
    setDashboardForm(dashboardDefaults)
    setDashboardOpen(true)
  }

  function openEditDashboard(dashboard: AnalyticsDashboard) {
    setEditing(dashboard)
    setDashboardForm({
      name: dashboard.name,
      description: dashboard.description || "",
      is_default: dashboard.is_default,
      is_active: dashboard.is_active,
    })
    setDashboardOpen(true)
  }

  function openCreateWidget(dashboardId = defaultDashboard?.id || "") {
    setEditingWidget(null)
    setWidgetForm({ dashboardId, title: "", type: "kpi" })
    setWidgetOpen(true)
  }

  function openEditWidget(widget: DashboardWidget) {
    setEditingWidget(widget)
    setWidgetForm({ dashboardId: widget.dashboard_id, title: widget.title, type: widget.type })
    setWidgetOpen(true)
  }

  function submitDashboard() {
    const payload = {
      name: dashboardForm.name,
      description: dashboardForm.description || undefined,
      is_default: dashboardForm.is_default,
      is_active: dashboardForm.is_active,
      layout: {},
    }
    if (editing) {
      updateDashboard.mutate({ id: editing.id, data: payload })
    } else {
      createDashboard.mutate(payload)
    }
  }

  function submitWidget() {
    if (editingWidget) {
      updateWidget.mutate({
        id: editingWidget.id,
        data: {
          title: widgetForm.title,
          type: widgetForm.type,
          config: editingWidget.config,
          position: editingWidget.position,
          size: editingWidget.size,
          order: editingWidget.order,
        },
      })
      return
    }

    addWidget.mutate({
      dashboardId: widgetForm.dashboardId,
      data: {
        title: widgetForm.title,
        type: widgetForm.type,
        config: { source: "analytics", period: "month" },
        position: { x: 0, y: 0 },
        size: { width: 4, height: 2 },
        order: 0,
      },
    })
  }

  function moveWidget(dashboard: AnalyticsDashboard, widgetId: string, direction: "up" | "down") {
    const ordered = [...dashboard.widgets].sort((a, b) => a.order - b.order)
    const index = ordered.findIndex((widget) => widget.id === widgetId)
    const target = direction === "up" ? index - 1 : index + 1
    if (index < 0 || target < 0 || target >= ordered.length) return

    const next = [...ordered]
    const [widget] = next.splice(index, 1)
    next.splice(target, 0, widget)
    reorderWidgets.mutate({ dashboardId: dashboard.id, widgetOrder: next.map((item) => item.id) })
  }

  if (dashboards.isLoading) return <AnalyticsLoading />

  return (
    <div className={cn("space-y-6", className)}>
      <AnalyticsPageHeader
        title="Analytics Dashboards"
        description="Create tenant dashboards and compose widgets against the backend dashboard API."
        icon={LayoutDashboard}
        actions={
          <>
            <PermissionGuard permission={ANALYTICS_PERMISSIONS.WIDGET_CREATE}>
              <Button variant="outline" onClick={() => openCreateWidget()} disabled={!items.length}>
                <BarChart3 className="mr-2 h-4 w-4" />
                Add Widget
              </Button>
            </PermissionGuard>
            <PermissionGuard permission={ANALYTICS_PERMISSIONS.DASHBOARD_CREATE}>
              <Button onClick={openCreateDashboard}>
                <Plus className="mr-2 h-4 w-4" />
                New Dashboard
              </Button>
            </PermissionGuard>
          </>
        }
      />

      {!items.length ? (
        <AnalyticsEmptyState title="No dashboards yet" description="Create a dashboard to organize KPIs, charts, tables, and trend widgets." />
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {items.map((dashboard) => (
            <Card key={dashboard.id}>
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <BarChart3 className="h-4 w-4 text-muted-foreground" />
                      {dashboard.name}
                    </CardTitle>
                    <CardDescription>{dashboard.description || "No description"}</CardDescription>
                  </div>
                  <div className="flex gap-1">
                    <PermissionGuard permission={ANALYTICS_PERMISSIONS.DASHBOARD_UPDATE}>
                      <Button variant="ghost" size="icon" onClick={() => openEditDashboard(dashboard)} aria-label="Edit dashboard">
                        <Pencil className="h-4 w-4" />
                      </Button>
                    </PermissionGuard>
                    <PermissionGuard permission={ANALYTICS_PERMISSIONS.DASHBOARD_DELETE}>
                      <Button variant="ghost" size="icon" onClick={() => deleteDashboard.mutate(dashboard.id)} aria-label="Delete dashboard">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </PermissionGuard>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                  <span>{dashboard.is_default ? "Default" : "Custom"}</span>
                  <span>{dashboard.is_active ? "Active" : "Inactive"}</span>
                  <span>Updated {formatDate(dashboard.updated_at)}</span>
                </div>
                <div className="space-y-3 rounded-md border bg-muted/20 p-4">
                  <div>
                    <h3 className="text-sm font-semibold">Widgets</h3>
                    <p className="text-sm text-muted-foreground">{dashboard.widgets.length} configured</p>
                  </div>
                  {dashboard.widgets.length ? (
                    <div className="space-y-2">
                      {[...dashboard.widgets].sort((a, b) => a.order - b.order).map((widget, index, sortedWidgets) => (
                        <div key={widget.id} className="flex items-center justify-between rounded-md border p-3">
                          <div>
                            <p className="text-sm font-medium">{widget.title}</p>
                            <p className="text-xs capitalize text-muted-foreground">{widget.type}</p>
                          </div>
                          <div className="flex gap-1">
                            <PermissionGuard permission={ANALYTICS_PERMISSIONS.WIDGET_UPDATE}>
                              <Button variant="ghost" size="icon" onClick={() => moveWidget(dashboard, widget.id, "up")} disabled={index === 0 || reorderWidgets.isPending} aria-label="Move widget up">
                                <ArrowUp className="h-4 w-4" />
                              </Button>
                              <Button variant="ghost" size="icon" onClick={() => moveWidget(dashboard, widget.id, "down")} disabled={index === sortedWidgets.length - 1 || reorderWidgets.isPending} aria-label="Move widget down">
                                <ArrowDown className="h-4 w-4" />
                              </Button>
                              <Button variant="ghost" size="icon" onClick={() => openEditWidget(widget)} aria-label="Edit widget">
                                <Pencil className="h-4 w-4" />
                              </Button>
                            </PermissionGuard>
                            <PermissionGuard permission={ANALYTICS_PERMISSIONS.WIDGET_DELETE}>
                              <Button variant="ghost" size="icon" onClick={() => deleteWidget.mutate(widget.id)} aria-label="Delete widget">
                                <Trash2 className="h-4 w-4" />
                              </Button>
                            </PermissionGuard>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <AnalyticsEmptyState title="No widgets" description="Add a widget to make this dashboard useful." />
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Dialog open={dashboardOpen} onOpenChange={setDashboardOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? "Edit dashboard" : "New dashboard"}</DialogTitle>
            <DialogDescription>Only backend-supported dashboard fields are collected here.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Name</Label>
              <Input value={dashboardForm.name} onChange={(event) => setDashboardForm((state) => ({ ...state, name: event.target.value }))} />
            </div>
            <div className="space-y-2">
              <Label>Description</Label>
              <Textarea value={dashboardForm.description} onChange={(event) => setDashboardForm((state) => ({ ...state, description: event.target.value }))} />
            </div>
            <div className="flex items-center justify-between rounded-md border p-3">
              <Label>Default dashboard</Label>
              <Switch checked={dashboardForm.is_default} onCheckedChange={(checked) => setDashboardForm((state) => ({ ...state, is_default: checked }))} />
            </div>
            <div className="flex items-center justify-between rounded-md border p-3">
              <Label>Active</Label>
              <Switch checked={dashboardForm.is_active} onCheckedChange={(checked) => setDashboardForm((state) => ({ ...state, is_active: checked }))} />
            </div>
            <Button className="w-full" onClick={submitDashboard} disabled={!dashboardForm.name || createDashboard.isPending || updateDashboard.isPending}>
              {editing ? "Save Dashboard" : "Create Dashboard"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={widgetOpen} onOpenChange={setWidgetOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editingWidget ? "Edit widget" : "Add widget"}</DialogTitle>
            <DialogDescription>Widget fields match the backend widget contract.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Dashboard</Label>
              <Select value={widgetForm.dashboardId} onValueChange={(value) => setWidgetForm((state) => ({ ...state, dashboardId: value }))}>
                <SelectTrigger><SelectValue placeholder="Select dashboard" /></SelectTrigger>
                <SelectContent>
                  {items.map((dashboard) => (
                    <SelectItem key={dashboard.id} value={dashboard.id}>{dashboard.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Title</Label>
              <Input value={widgetForm.title} onChange={(event) => setWidgetForm((state) => ({ ...state, title: event.target.value }))} />
            </div>
            <div className="space-y-2">
              <Label>Type</Label>
              <Select value={widgetForm.type} onValueChange={(value) => setWidgetForm((state) => ({ ...state, type: value as WidgetType }))}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {WIDGET_TYPES.map((type) => (
                    <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button className="w-full" onClick={submitWidget} disabled={!widgetForm.dashboardId || !widgetForm.title || addWidget.isPending || updateWidget.isPending}>
              {editingWidget ? "Save Widget" : "Add Widget"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}
