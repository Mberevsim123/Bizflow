"use client"

import { useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { CheckCircle, ClipboardList, Eye, Play, Plus, RefreshCw } from "lucide-react"
import { useCompleteCount, useCounts, useStartCount } from "@/features/inventory/hooks"
import { COUNT_STATUSES } from "@/features/inventory/constants"
import type { InventoryCount } from "@/features/inventory/types"
import { useOrganizationStore } from "@/stores"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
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
import {
  InventoryEmptyState,
  InventoryErrorState,
  InventoryListSkeleton,
  InventoryMetricCard,
  InventoryPageHeader,
  InventorySectionCard,
  InventoryStatusBadge,
  formatInventoryDate,
  formatInventoryLabel,
  formatInventoryNumber,
} from "./inventory-ui"

interface CountListProps {
  className?: string
}

export function CountList({ className }: CountListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [statusFilter, setStatusFilter] = useState("all")
  const [selectedCount, setSelectedCount] = useState<InventoryCount | null>(null)
  const [actionType, setActionType] = useState<"start" | "complete" | null>(null)

  const { data, isLoading, error, refetch } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    status: statusFilter === "all" ? undefined : statusFilter,
  })

  const counts = useMemo(() => data?.items || [], [data?.items])
  const startCount = useStartCount()
  const completeCount = useCompleteCount()

  const summary = useMemo(
    () =>
      counts.reduce(
        (acc, count) => ({
          pending: acc.pending + (count.status === "pending" ? 1 : 0),
          inProgress: acc.inProgress + (count.status === "in_progress" ? 1 : 0),
          completed: acc.completed + (count.status === "completed" ? 1 : 0),
        }),
        { pending: 0, inProgress: 0, completed: 0 }
      ),
    [counts]
  )

  const handleStart = () => {
    if (!selectedCount) return
    startCount.mutate(selectedCount.id, {
      onSuccess: () => {
        setSelectedCount(null)
        setActionType(null)
        refetch()
      },
    })
  }

  const handleComplete = () => {
    if (!selectedCount) return
    completeCount.mutate(
      {
        countId: selectedCount.id,
        data: {
          apply_adjustments: true,
          items: selectedCount.items.map((item) => ({
            product_id: item.product_id,
            variant_id: item.variant_id,
            counted_quantity: item.counted_quantity ?? item.system_quantity,
            notes: item.notes,
          })),
        },
      },
      {
        onSuccess: () => {
          setSelectedCount(null)
          setActionType(null)
          refetch()
        },
      }
    )
  }

  if (isLoading) return <InventoryListSkeleton />
  if (error) return <InventoryErrorState title="Failed to load inventory counts" onRetry={() => refetch()} />

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Inventory Counts"
        description="Plan, record, and complete physical stock counts with variance visibility."
        icon={ClipboardList}
        actions={
          <>
            <PermissionGuard permission="inventory.count.create">
              <Button onClick={() => router.push("/inventory/counts/create" as Route)}>
                <Plus className="mr-2 h-4 w-4" />
                Create Count
              </Button>
            </PermissionGuard>
            <Button variant="outline" size="icon" aria-label="Refresh counts" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Counts" value={formatInventoryNumber(data?.total || 0)} icon={ClipboardList} />
        <InventoryMetricCard label="Pending" value={formatInventoryNumber(summary.pending)} icon={ClipboardList} tone="warning" />
        <InventoryMetricCard label="In Progress" value={formatInventoryNumber(summary.inProgress)} icon={Play} tone="info" />
        <InventoryMetricCard label="Completed" value={formatInventoryNumber(summary.completed)} icon={CheckCircle} tone="success" />
      </div>

      <InventorySectionCard
        title="Count Register"
        icon={ClipboardList}
        action={
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-44">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {COUNT_STATUSES.map((status) => (
                <SelectItem key={status.value} value={status.value}>{status.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        }
      >
        {counts.length === 0 ? (
          <InventoryEmptyState icon={ClipboardList} title="No inventory counts found" description="Create a count when a warehouse needs physical verification." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Count</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Scheduled</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {counts.map((count) => (
                <TableRow key={count.id}>
                  <TableCell className="font-mono text-xs">{count.count_number}</TableCell>
                  <TableCell>{count.warehouse_name || count.warehouse_id}</TableCell>
                  <TableCell>{formatInventoryLabel(count.count_type)}</TableCell>
                  <TableCell>{formatInventoryNumber(count.items?.length || 0)}</TableCell>
                  <TableCell>{formatInventoryDate(count.scheduled_date)}</TableCell>
                  <TableCell>
                    <InventoryStatusBadge status={count.status} />
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-1">
                      <Button variant="ghost" size="icon" aria-label="View count" onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}>
                        <Eye className="h-4 w-4" />
                      </Button>
                      {count.status === "pending" && (
                        <PermissionGuard permission="inventory.count.start">
                          <Button variant="ghost" size="sm" onClick={() => { setSelectedCount(count); setActionType("start") }}>
                            Start
                          </Button>
                        </PermissionGuard>
                      )}
                      {count.status === "in_progress" && (
                        <>
                          <Button variant="ghost" size="sm" onClick={() => router.push(`/inventory/counts/${count.id}/record` as Route)}>
                            Record
                          </Button>
                          <PermissionGuard permission="inventory.count.complete">
                            <Button variant="ghost" size="sm" onClick={() => { setSelectedCount(count); setActionType("complete") }}>
                              Complete
                            </Button>
                          </PermissionGuard>
                        </>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </InventorySectionCard>

      <AlertDialog open={!!selectedCount && actionType === "start"} onOpenChange={(open) => !open && setSelectedCount(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Start Inventory Count</AlertDialogTitle>
            <AlertDialogDescription>Start this count and make it available for recording quantities.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleStart}>{startCount.isPending ? "Starting..." : "Start"}</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={!!selectedCount && actionType === "complete"} onOpenChange={(open) => !open && setSelectedCount(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Complete Inventory Count</AlertDialogTitle>
            <AlertDialogDescription>This will complete the count and apply recorded stock adjustments.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleComplete}>{completeCount.isPending ? "Completing..." : "Complete"}</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
