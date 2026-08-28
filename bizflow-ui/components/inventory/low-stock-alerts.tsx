"use client"

import { useState } from "react"
import { CheckCircle, RefreshCw, Filter } from "lucide-react"
import { useAlerts, useResolveAlert } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { ALERT_TYPES } from "@/features/inventory/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"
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

interface AlertListProps {
  className?: string
}

export function AlertList({ className }: AlertListProps) {
  const { currentOrganization } = useOrganizationStore()
  const [showResolved, setShowResolved] = useState(false)
  const [selectedAlert, setSelectedAlert] = useState<any>(null)

  const { data, isLoading, error, refetch } = useAlerts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    unresolved_only: !showResolved,
  })

  const alerts = data?.items || []
  const resolveAlert = useResolveAlert()

  const handleResolve = () => {
    if (!selectedAlert) return
    resolveAlert.mutate(
      { alertId: selectedAlert.id, resolvedBy: "current-user-id" },
      {
        onSuccess: () => {
          setSelectedAlert(null)
          refetch()
        },
      }
    )
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load alerts</p>
        <Button variant="outline" onClick={() => refetch()} className="mt-4">
          <RefreshCw className="mr-2 h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  const unresolvedCount = alerts.filter((a) => !a.is_resolved).length

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold">Low Stock Alerts</h2>
          <p className="text-muted-foreground">
            {unresolvedCount > 0
              ? `${unresolvedCount} unresolved alert${unresolvedCount > 1 ? "s" : ""}`
              : "No unresolved alerts"}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant={showResolved ? "default" : "outline"}
            onClick={() => setShowResolved(!showResolved)}
            className="gap-2"
          >
            <Filter className="h-4 w-4" />
            {showResolved ? "Show Unresolved" : "Show Resolved"}
          </Button>
          <Button variant="outline" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {alerts.length === 0 ? (
        <Card className="p-8 text-center">
          <CheckCircle className="mx-auto h-12 w-12 text-green-500" />
          <p className="mt-4 text-muted-foreground">No alerts found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Current Stock</TableHead>
                <TableHead>Threshold</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {alerts.map((alert) => {
                const alertTypeLabel = ALERT_TYPES.find((a) => a.value === alert.alert_type)?.label || alert.alert_type

                return (
                  <TableRow key={alert.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{alert.product_name || "Unknown Product"}</p>
                        {alert.product_sku && (
                          <p className="text-xs text-muted-foreground">SKU: {alert.product_sku}</p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{alert.warehouse_name || "Unknown"}</TableCell>
                    <TableCell>
                      <Badge variant={alert.alert_type === "out_of_stock" ? "destructive" : "outline"}>
                        {alertTypeLabel}
                      </Badge>
                    </TableCell>
                    <TableCell>{alert.current_quantity}</TableCell>
                    <TableCell>{alert.threshold_quantity}</TableCell>
                    <TableCell>
                      <Badge variant={alert.is_resolved ? "success" : "destructive"}>
                        {alert.is_resolved ? "Resolved" : "Active"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      {!alert.is_resolved && (
                        <PermissionGuard permission="inventory.alert.resolve">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-green-600 hover:text-green-700"
                            onClick={() => setSelectedAlert(alert)}
                          >
                            <CheckCircle className="mr-1 h-4 w-4" />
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
        </div>
      )}

      {/* Resolve Dialog */}
      <AlertDialog open={!!selectedAlert} onOpenChange={(open) => !open && setSelectedAlert(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Resolve Alert</AlertDialogTitle>
            <AlertDialogDescription>
              Mark this alert as resolved. This will remove it from the active alerts list.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleResolve} className="bg-green-600 hover:bg-green-700">
              {resolveAlert.isPending ? "Resolving..." : "Resolve Alert"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}