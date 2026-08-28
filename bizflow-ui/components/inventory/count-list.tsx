"use client"

import { useRouter } from "next/navigation"
import type { Route } from "next"
import { useState } from "react"
import { Plus, RefreshCw, Eye, Play, CheckCircle } from "lucide-react"
import { useCounts, useStartCount, useCompleteCount } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { COUNT_STATUSES, COUNT_STATUS_COLORS } from "@/features/inventory/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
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

interface CountListProps {
  className?: string
}

export function CountList({ className }: CountListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [statusFilter, setStatusFilter] = useState<string>("")
  const [selectedCount, setSelectedCount] = useState<any>(null)
  const [actionType, setActionType] = useState<"start" | "complete" | null>(null)

  const { data, isLoading, error, refetch } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    status: statusFilter || undefined,
  })

  const counts = data?.items || []

  const startCount = useStartCount()
  const completeCount = useCompleteCount()

  const handleStart = () => {
    if (!selectedCount) return
    startCount.mutate(
      { countId: selectedCount.id, startedBy: "current-user-id" },
      {
        onSuccess: () => {
          setSelectedCount(null)
          setActionType(null)
          refetch()
        },
      }
    )
  }

  const handleComplete = () => {
    if (!selectedCount) return
    completeCount.mutate({
      countId: selectedCount.id,
      data: {
        completed_by: "current-user-id",
        apply_adjustments: true,
        items: selectedCount.items?.map((item: any) => ({
          product_id: item.product_id,
          variant_id: item.variant_id,
          counted_quantity: item.counted_quantity || item.system_quantity,
          notes: item.notes,
        })) || [],
      },
    }, {
      onSuccess: () => {
        setSelectedCount(null)
        setActionType(null)
        refetch()
      },
    })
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
        <p className="text-destructive">Failed to load counts</p>
        <Button variant="outline" onClick={() => refetch()} className="mt-4">
          <RefreshCw className="mr-2 h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold">Inventory Counts</h2>
          <p className="text-muted-foreground">Manage inventory counting cycles</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.count.create">
            <Button onClick={() => router.push("/inventory/counts/create" as Route)}>
              <Plus className="mr-2 h-4 w-4" />
              Create Count
            </Button>
          </PermissionGuard>
          <Button variant="outline" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <Select value={statusFilter} onValueChange={setStatusFilter}>
        <SelectTrigger className="w-[180px]">
          <SelectValue placeholder="Status" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All Status</SelectItem>
          {COUNT_STATUSES.map((status) => (
            <SelectItem key={status.value} value={status.value}>
              {status.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {counts.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground">No counts found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Count #</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {counts.map((count) => {
                const statusColor = COUNT_STATUS_COLORS[count.status] || "bg-gray-100 text-gray-700"
                const statusLabel = COUNT_STATUSES.find((s) => s.value === count.status)?.label || count.status

                return (
                  <TableRow key={count.id}>
                    <TableCell>
                      <code className="font-mono text-sm">{count.count_number}</code>
                    </TableCell>
                    <TableCell>{count.warehouse_name || "Unknown"}</TableCell>
                    <TableCell>
                      <Badge variant="outline">{count.count_type}</Badge>
                    </TableCell>
                    <TableCell>{count.items?.length || 0} items</TableCell>
                    <TableCell>
                      <Badge className={statusColor}>{statusLabel}</Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => router.push(`/inventory/counts/${count.id}` as Route)}
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                        {count.status === "pending" && (
                          <PermissionGuard permission="inventory.count.start">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-blue-600"
                              onClick={() => {
                                setSelectedCount(count)
                                setActionType("start")
                              }}
                            >
                              <Play className="h-4 w-4" />
                            </Button>
                          </PermissionGuard>
                        )}
                        {count.status === "in_progress" && (
                          <PermissionGuard permission="inventory.count.complete">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-green-600"
                              onClick={() => {
                                setSelectedCount(count)
                                setActionType("complete")
                              }}
                            >
                              <CheckCircle className="h-4 w-4" />
                            </Button>
                          </PermissionGuard>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </div>
      )}

      <AlertDialog
        open={!!selectedCount && actionType === "start"}
        onOpenChange={(open) => !open && setSelectedCount(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Start Inventory Count</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to start this inventory count?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleStart} className="bg-blue-600 hover:bg-blue-700">
              {startCount.isPending ? "Starting..." : "Start"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={!!selectedCount && actionType === "complete"}
        onOpenChange={(open) => !open && setSelectedCount(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Complete Inventory Count</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to complete this inventory count? This will apply adjustments to stock levels.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleComplete} className="bg-green-600 hover:bg-green-700">
              {completeCount.isPending ? "Completing..." : "Complete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}