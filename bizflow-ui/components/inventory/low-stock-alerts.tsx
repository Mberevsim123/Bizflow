"use client"

import { useMemo, useState } from "react"
import { AlertTriangle, CheckCircle, Filter, RefreshCw, Sparkles } from "lucide-react"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { useAlerts, useResolveAlert } from "@/features/inventory/hooks"
import { ALERT_TYPES } from "@/features/inventory/constants"
import type { LowStockAlert } from "@/features/inventory/types"
import { useOrganizationStore } from "@/stores"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useToast } from "@/hooks/use-toast"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { cn } from "@/lib/utils"
import { InventoryAIAnalysis } from "./inventory-ai-analysis"
import {
  InventoryEmptyState,
  InventoryErrorState,
  InventoryListSkeleton,
  InventoryMetricCard,
  InventoryPageHeader,
  InventorySectionCard,
  InventoryStatusBadge,
  formatInventoryDate,
  formatInventoryNumber,
} from "./inventory-ui"

interface AlertListProps {
  className?: string
}

export function AlertList({ className }: AlertListProps) {
  const { currentOrganization } = useOrganizationStore()
  const { toast } = useToast()
  const agentAction = useAgentAction()
  const [showResolved, setShowResolved] = useState(false)
  const [selectedAlert, setSelectedAlert] = useState<LowStockAlert | null>(null)
  const [alertAnalysis, setAlertAnalysis] = useState<AgentAnalysisResult | null>(null)

  const { data, isLoading, error, refetch } = useAlerts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    unresolved_only: !showResolved,
  })

  const alerts = useMemo(() => data?.items || [], [data?.items])
  const resolveAlert = useResolveAlert()

  const summary = useMemo(
    () =>
      alerts.reduce(
        (acc, alert) => ({
          active: acc.active + (!alert.is_resolved ? 1 : 0),
          resolved: acc.resolved + (alert.is_resolved ? 1 : 0),
          out: acc.out + (alert.alert_type === "out_of_stock" ? 1 : 0),
        }),
        { active: 0, resolved: 0, out: 0 }
      ),
    [alerts]
  )

  const handleResolve = () => {
    if (!selectedAlert) return
    resolveAlert.mutate(selectedAlert.id, {
      onSuccess: () => {
        setSelectedAlert(null)
        refetch()
      },
    })
  }

  const handleAnalyzeAlerts = async () => {
    const response = await agentAction.mutateAsync({
      context: {
        domain: "inventory",
        resource: "low_stock_alert",
        action: "analyze_low_stock_alerts",
        route: "/inventory/alerts",
        routeId: "inventory.alerts",
        selectedResourceIds: alerts.map((alert) => alert.id),
        formContext: {
          show_resolved: showResolved,
        },
      },
      input: {
        summary,
        show_resolved: showResolved,
        alerts: alerts.slice(0, 50).map((alert) => ({
          id: alert.id,
          product_id: alert.product_id,
          product_name: alert.product_name,
          product_sku: alert.product_sku,
          warehouse_id: alert.warehouse_id,
          warehouse_name: alert.warehouse_name,
          alert_type: alert.alert_type,
          current_quantity: alert.current_quantity,
          threshold_quantity: alert.threshold_quantity,
          is_resolved: alert.is_resolved,
        })),
      },
      prompt:
        'Analyze these inventory alerts and recommend replenishment priorities. Return only JSON: {"status":"success","type":"analysis","resource":"low_stock_alert","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]}}.',
    })

    if (response.result.type === "analysis") {
      setAlertAnalysis(response.result)
      toast.success("Low-stock analysis ready")
      return
    }

    toast.error("Low-stock analysis unavailable", response.result.message || "The agent did not return alert analysis.")
  }

  if (isLoading) return <InventoryListSkeleton />
  if (error) return <InventoryErrorState title="Failed to load low stock alerts" onRetry={() => refetch()} />

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Low Stock Alerts"
        description="Prioritize replenishment risks and resolve alerts when stock health is restored."
        icon={AlertTriangle}
        actions={
          <>
            <Button variant="outline" onClick={handleAnalyzeAlerts} disabled={agentAction.isPending || alerts.length === 0}>
              <Sparkles className="mr-2 h-4 w-4" />
              {agentAction.isPending ? "Analyzing..." : "Analyze Low Stock"}
            </Button>
            <Button variant={showResolved ? "default" : "outline"} onClick={() => setShowResolved(!showResolved)}>
              <Filter className="mr-2 h-4 w-4" />
              {showResolved ? "Active Only" : "Include Resolved"}
            </Button>
            <Button variant="outline" size="icon" aria-label="Refresh alerts" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      {alertAnalysis && <InventoryAIAnalysis title="Low-Stock Intelligence" analysis={alertAnalysis} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Alerts" value={formatInventoryNumber(data?.total || 0)} icon={AlertTriangle} tone={summary.active > 0 ? "danger" : "default"} />
        <InventoryMetricCard label="Active" value={formatInventoryNumber(summary.active)} icon={AlertTriangle} tone={summary.active > 0 ? "danger" : "default"} />
        <InventoryMetricCard label="Out of Stock" value={formatInventoryNumber(summary.out)} icon={AlertTriangle} tone={summary.out > 0 ? "danger" : "default"} />
        <InventoryMetricCard label="Resolved" value={formatInventoryNumber(summary.resolved)} icon={CheckCircle} tone="success" />
      </div>

      <InventorySectionCard title="Alert Register" icon={AlertTriangle}>
        {alerts.length === 0 ? (
          <InventoryEmptyState
            icon={CheckCircle}
            title="No alerts found"
            description="There are no low-stock or out-of-stock alerts for the selected view."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="min-w-56">Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Current</TableHead>
                <TableHead>Threshold</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Resolved</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {alerts.map((alert) => {
                const alertTypeLabel = ALERT_TYPES.find((type) => type.value === alert.alert_type)?.label || alert.alert_type

                return (
                  <TableRow key={alert.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{alert.product_name || "Unknown product"}</p>
                        <p className="break-all font-mono text-xs text-muted-foreground">{alert.product_sku || alert.product_id}</p>
                      </div>
                    </TableCell>
                    <TableCell>{alert.warehouse_name || alert.warehouse_id}</TableCell>
                    <TableCell>
                      <InventoryStatusBadge status={alert.alert_type} label={alertTypeLabel} />
                    </TableCell>
                    <TableCell>{formatInventoryNumber(alert.current_quantity)}</TableCell>
                    <TableCell>{formatInventoryNumber(alert.threshold_quantity)}</TableCell>
                    <TableCell>
                      <InventoryStatusBadge status={alert.is_resolved ? "resolved" : "unresolved"} label={alert.is_resolved ? "Resolved" : "Active"} />
                    </TableCell>
                    <TableCell>{alert.resolved_at ? formatInventoryDate(alert.resolved_at) : "Not resolved"}</TableCell>
                    <TableCell className="text-right">
                      {!alert.is_resolved && (
                        <PermissionGuard permission="inventory.alert.resolve">
                          <Button variant="ghost" size="sm" onClick={() => setSelectedAlert(alert)}>
                            Resolve
                          </Button>
                        </PermissionGuard>
                      )}
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        )}
      </InventorySectionCard>

      <AlertDialog open={!!selectedAlert} onOpenChange={(open) => !open && setSelectedAlert(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Resolve Alert</AlertDialogTitle>
            <AlertDialogDescription>Mark this alert as resolved. The backend records the acting user automatically.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleResolve}>{resolveAlert.isPending ? "Resolving..." : "Resolve Alert"}</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
