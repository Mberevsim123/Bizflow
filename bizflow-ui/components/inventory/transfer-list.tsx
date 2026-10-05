"use client"

import { useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { Package, Plus, RefreshCw, Truck, Warehouse } from "lucide-react"
import { useApproveTransfer, useReceiveTransfer, useShipTransfer, useTransfers } from "@/features/inventory/hooks"
import { TRANSFER_STATUSES } from "@/features/inventory/constants"
import type { StockTransfer } from "@/features/inventory/types"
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
  EMPTY_VALUE,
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

interface TransferListProps {
  className?: string
}

export function TransferList({ className }: TransferListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [statusFilter, setStatusFilter] = useState("all")
  const [selectedTransfer, setSelectedTransfer] = useState<StockTransfer | null>(null)
  const [actionType, setActionType] = useState<"approve" | "ship" | "receive" | null>(null)

  const { data, isLoading, error, refetch } = useTransfers({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    status: statusFilter === "all" ? undefined : statusFilter,
  })

  const transfers = useMemo(() => data?.items || [], [data?.items])
  const approveTransfer = useApproveTransfer()
  const shipTransfer = useShipTransfer()
  const receiveTransfer = useReceiveTransfer()

  const summary = useMemo(
    () =>
      transfers.reduce(
        (acc, transfer) => ({
          pending: acc.pending + (transfer.status === "pending" ? 1 : 0),
          inTransit: acc.inTransit + (transfer.status === "shipped" ? 1 : 0),
          items: acc.items + (transfer.items?.length || 0),
        }),
        { pending: 0, inTransit: 0, items: 0 }
      ),
    [transfers]
  )

  const runAction = () => {
    if (!selectedTransfer || !actionType) return
    const options = {
      onSuccess: () => {
        setSelectedTransfer(null)
        setActionType(null)
        refetch()
      },
    }
    if (actionType === "approve") approveTransfer.mutate(selectedTransfer.id, options)
    if (actionType === "ship") shipTransfer.mutate({ transferId: selectedTransfer.id }, options)
    if (actionType === "receive") receiveTransfer.mutate({ transferId: selectedTransfer.id }, options)
  }

  if (isLoading) return <InventoryListSkeleton />
  if (error) return <InventoryErrorState title="Failed to load stock transfers" onRetry={() => refetch()} />

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Stock Transfers"
        description="Coordinate stock movements between warehouses from request through receipt."
        icon={Truck}
        actions={
          <>
            <PermissionGuard permission="inventory.transfer.create">
              <Button onClick={() => router.push("/inventory/transfers/create" as Route)}>
                <Plus className="mr-2 h-4 w-4" />
                Create Transfer
              </Button>
            </PermissionGuard>
            <Button variant="outline" size="icon" aria-label="Refresh transfers" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Transfers" value={formatInventoryNumber(data?.total || 0)} icon={Truck} />
        <InventoryMetricCard label="Pending" value={formatInventoryNumber(summary.pending)} icon={Warehouse} tone="warning" />
        <InventoryMetricCard label="In Transit" value={formatInventoryNumber(summary.inTransit)} icon={Truck} tone="info" />
        <InventoryMetricCard label="Line Items" value={formatInventoryNumber(summary.items)} icon={Package} />
      </div>

      <InventorySectionCard
        title="Transfer Register"
        icon={Truck}
        action={
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-44">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {TRANSFER_STATUSES.map((status) => (
                <SelectItem key={status.value} value={status.value}>{status.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        }
      >
        {transfers.length === 0 ? (
          <InventoryEmptyState icon={Truck} title="No transfers found" description="Create a transfer to move stock between warehouses." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Transfer</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Destination</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Expected</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {transfers.map((transfer) => (
                <TableRow key={transfer.id}>
                  <TableCell className="font-mono text-xs">{transfer.transfer_number}</TableCell>
                  <TableCell>{transfer.source_warehouse_name || transfer.source_warehouse_id}</TableCell>
                  <TableCell>{transfer.destination_warehouse_name || transfer.destination_warehouse_id}</TableCell>
                  <TableCell>{formatInventoryNumber(transfer.items?.length || 0)}</TableCell>
                  <TableCell>{transfer.expected_delivery_date ? formatInventoryDate(transfer.expected_delivery_date) : EMPTY_VALUE}</TableCell>
                  <TableCell>
                    <InventoryStatusBadge status={transfer.status} />
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-1">
                      {transfer.status === "pending" && (
                        <PermissionGuard permission="inventory.transfer.approve">
                          <Button variant="ghost" size="sm" onClick={() => { setSelectedTransfer(transfer); setActionType("approve") }}>
                            Approve
                          </Button>
                        </PermissionGuard>
                      )}
                      {transfer.status === "approved" && (
                        <PermissionGuard permission="inventory.transfer.ship">
                          <Button variant="ghost" size="sm" onClick={() => { setSelectedTransfer(transfer); setActionType("ship") }}>
                            Ship
                          </Button>
                        </PermissionGuard>
                      )}
                      {(transfer.status === "shipped" || transfer.status === "approved") && (
                        <PermissionGuard permission="inventory.transfer.receive">
                          <Button variant="ghost" size="sm" onClick={() => { setSelectedTransfer(transfer); setActionType("receive") }}>
                            Receive
                          </Button>
                        </PermissionGuard>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </InventorySectionCard>

      <AlertDialog open={!!selectedTransfer && !!actionType} onOpenChange={(open) => !open && setSelectedTransfer(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {actionType === "approve" && "Approve Transfer"}
              {actionType === "ship" && "Ship Transfer"}
              {actionType === "receive" && "Receive Transfer"}
            </AlertDialogTitle>
            <AlertDialogDescription>
              Confirm this transfer status update. The backend will record the acting user automatically.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={runAction}>
              {actionType === "approve" && (approveTransfer.isPending ? "Approving..." : "Approve")}
              {actionType === "ship" && (shipTransfer.isPending ? "Shipping..." : "Ship")}
              {actionType === "receive" && (receiveTransfer.isPending ? "Receiving..." : "Receive")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
