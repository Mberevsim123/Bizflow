"use client"

import { useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { CheckCircle, ClipboardList, Plus, RefreshCw, Truck, XCircle } from "lucide-react"
import { useApproveMovement, useMovements, useRejectMovement } from "@/features/inventory/hooks"
import { MOVEMENT_STATUSES, MOVEMENT_TYPES } from "@/features/inventory/constants"
import type { InventoryMovement } from "@/features/inventory/types"
import { useOrganizationStore } from "@/stores"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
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
  EMPTY_VALUE,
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

interface MovementListProps {
  className?: string
}

export function MovementList({ className }: MovementListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [movementType, setMovementType] = useState("all")
  const [statusFilter, setStatusFilter] = useState("all")
  const [selectedMovement, setSelectedMovement] = useState<InventoryMovement | null>(null)
  const [actionType, setActionType] = useState<"approve" | "reject" | null>(null)
  const [rejectReason, setRejectReason] = useState("")

  const { data, isLoading, error, refetch } = useMovements({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    movement_type: movementType === "all" ? undefined : movementType,
    status: statusFilter === "all" ? undefined : statusFilter,
  })

  const movements = useMemo(() => data?.items || [], [data?.items])
  const approveMovement = useApproveMovement()
  const rejectMovement = useRejectMovement()

  const summary = useMemo(
    () =>
      movements.reduce(
        (acc, movement) => ({
          pending: acc.pending + (movement.status === "pending" ? 1 : 0),
          completed: acc.completed + (movement.status === "completed" ? 1 : 0),
          items: acc.items + (movement.items?.length || 0),
        }),
        { pending: 0, completed: 0, items: 0 }
      ),
    [movements]
  )

  const handleApprove = () => {
    if (!selectedMovement) return
    approveMovement.mutate(selectedMovement.id, {
      onSuccess: () => {
        setSelectedMovement(null)
        setActionType(null)
        refetch()
      },
    })
  }

  const handleReject = () => {
    if (!selectedMovement) return
    rejectMovement.mutate(
      { movementId: selectedMovement.id, reason: rejectReason.trim() || "No reason provided" },
      {
        onSuccess: () => {
          setSelectedMovement(null)
          setActionType(null)
          setRejectReason("")
          refetch()
        },
      }
    )
  }

  if (isLoading) return <InventoryListSkeleton />
  if (error) return <InventoryErrorState title="Failed to load inventory movements" onRetry={() => refetch()} />

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Inventory Movements"
        description="Review inbound, outbound, adjustments, transfers, returns, receipts, and shipments."
        icon={Truck}
        actions={
          <>
            <PermissionGuard permission="inventory.movement.create">
              <Button onClick={() => router.push("/inventory/movements/create" as Route)}>
                <Plus className="mr-2 h-4 w-4" />
                Create Movement
              </Button>
            </PermissionGuard>
            <Button variant="outline" size="icon" aria-label="Refresh movements" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Movements" value={formatInventoryNumber(data?.total || 0)} icon={Truck} />
        <InventoryMetricCard label="Pending" value={formatInventoryNumber(summary.pending)} icon={ClipboardList} tone="warning" />
        <InventoryMetricCard label="Completed" value={formatInventoryNumber(summary.completed)} icon={CheckCircle} tone="success" />
        <InventoryMetricCard label="Line Items" value={formatInventoryNumber(summary.items)} icon={ClipboardList} />
      </div>

      <InventorySectionCard
        title="Movement Register"
        icon={Truck}
        action={
          <div className="flex flex-wrap gap-2">
            <Select value={movementType} onValueChange={setMovementType}>
              <SelectTrigger className="w-44">
                <SelectValue placeholder="Type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                {MOVEMENT_TYPES.map((type) => (
                  <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-44">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                {MOVEMENT_STATUSES.map((status) => (
                  <SelectItem key={status.value} value={status.value}>{status.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        }
      >
        {movements.length === 0 ? (
          <InventoryEmptyState
            icon={Truck}
            title="No movements found"
            description="Create a movement when stock changes outside automated sales, purchasing, or transfer flows."
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Type</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Movement Date</TableHead>
                <TableHead>Reference</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {movements.map((movement) => {
                const typeLabel = MOVEMENT_TYPES.find((type) => type.value === movement.movement_type)?.label || formatInventoryLabel(movement.movement_type)
                return (
                  <TableRow key={movement.id}>
                    <TableCell>
                      <InventoryStatusBadge status={movement.movement_type} label={typeLabel} />
                    </TableCell>
                    <TableCell>{movement.warehouse_name || movement.warehouse_id}</TableCell>
                    <TableCell>{formatInventoryNumber(movement.items?.length || 0)}</TableCell>
                    <TableCell>{formatInventoryDate(movement.movement_date)}</TableCell>
                    <TableCell>{movement.reference_type ? `${formatInventoryLabel(movement.reference_type)} ${movement.reference_id?.slice(0, 8)}` : EMPTY_VALUE}</TableCell>
                    <TableCell>
                      <InventoryStatusBadge status={movement.status} />
                    </TableCell>
                    <TableCell className="text-right">
                      {movement.status === "pending" && (
                        <div className="flex justify-end gap-1">
                          <PermissionGuard permission="inventory.movement.approve">
                            <Button variant="ghost" size="sm" onClick={() => { setSelectedMovement(movement); setActionType("approve") }}>
                              Approve
                            </Button>
                          </PermissionGuard>
                          <PermissionGuard permission="inventory.movement.reject">
                            <Button variant="ghost" size="icon" aria-label="Reject movement" className="text-destructive" onClick={() => { setSelectedMovement(movement); setActionType("reject") }}>
                              <XCircle className="h-4 w-4" />
                            </Button>
                          </PermissionGuard>
                        </div>
                      )}
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        )}
      </InventorySectionCard>

      <AlertDialog open={actionType === "approve" && !!selectedMovement} onOpenChange={(open) => !open && setSelectedMovement(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Approve Movement</AlertDialogTitle>
            <AlertDialogDescription>Approve this inventory movement for processing.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleApprove}>{approveMovement.isPending ? "Approving..." : "Approve"}</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={actionType === "reject" && !!selectedMovement} onOpenChange={(open) => !open && setSelectedMovement(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Reject Movement</AlertDialogTitle>
            <AlertDialogDescription>Provide a short reason for rejecting this movement.</AlertDialogDescription>
          </AlertDialogHeader>
          <Input placeholder="Rejection reason" value={rejectReason} onChange={(event) => setRejectReason(event.target.value)} />
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleReject} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
              {rejectMovement.isPending ? "Rejecting..." : "Reject"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
