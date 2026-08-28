"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Plus, RefreshCw, Eye, CheckCircle, Truck, Package } from "lucide-react"
import { useTransfers, useApproveTransfer, useShipTransfer, useReceiveTransfer } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { TRANSFER_STATUSES, TRANSFER_STATUS_COLORS } from "@/features/inventory/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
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

interface TransferListProps {
  className?: string
}

export function TransferList({ className }: TransferListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [statusFilter, setStatusFilter] = useState<string>("")
  const [selectedTransfer, setSelectedTransfer] = useState<any>(null)
  const [actionType, setActionType] = useState<"approve" | "ship" | "receive" | null>(null)

  const { data, isLoading, error, refetch } = useTransfers({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    status: statusFilter || undefined,
  })

  const transfers = data?.items || []

  const approveTransfer = useApproveTransfer()
  const shipTransfer = useShipTransfer()
  const receiveTransfer = useReceiveTransfer()

  const handleApprove = () => {
    if (!selectedTransfer) return
    approveTransfer.mutate(
      { transferId: selectedTransfer.id, approvedBy: "current-user-id" },
      {
        onSuccess: () => {
          setSelectedTransfer(null)
          setActionType(null)
          refetch()
        },
      }
    )
  }

  const handleShip = () => {
    if (!selectedTransfer) return
    shipTransfer.mutate(
      { transferId: selectedTransfer.id },
      {
        onSuccess: () => {
          setSelectedTransfer(null)
          setActionType(null)
          refetch()
        },
      }
    )
  }

  const handleReceive = () => {
    if (!selectedTransfer) return
    receiveTransfer.mutate(
      { transferId: selectedTransfer.id },
      {
        onSuccess: () => {
          setSelectedTransfer(null)
          setActionType(null)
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
        <p className="text-destructive">Failed to load transfers</p>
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
          <h2 className="text-2xl font-bold">Stock Transfers</h2>
          <p className="text-muted-foreground">Manage stock transfers between warehouses</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.transfer.create">
            <Button onClick={() => router.push("/inventory/transfers/create")}>
              <Plus className="mr-2 h-4 w-4" />
              Create Transfer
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
          {TRANSFER_STATUSES.map((status) => (
            <SelectItem key={status.value} value={status.value}>
              {status.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {transfers.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground">No transfers found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Transfer #</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Destination</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {transfers.map((transfer) => {
                const statusColor = TRANSFER_STATUS_COLORS[transfer.status] || "bg-gray-100 text-gray-700"
                const statusLabel = TRANSFER_STATUSES.find((s) => s.value === transfer.status)?.label || transfer.status

                return (
                  <TableRow key={transfer.id}>
                    <TableCell>
                      <code className="font-mono text-sm">{transfer.transfer_number}</code>
                    </TableCell>
                    <TableCell>{transfer.source_warehouse_name || "Unknown"}</TableCell>
                    <TableCell>{transfer.destination_warehouse_name || "Unknown"}</TableCell>
                    <TableCell>{transfer.items?.length || 0} items</TableCell>
                    <TableCell>
                      <Badge className={statusColor}>{statusLabel}</Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button variant="ghost" size="icon">
                          <Eye className="h-4 w-4" />
                        </Button>
                        {transfer.status === "pending" && (
                          <PermissionGuard permission="inventory.transfer.approve">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-green-600"
                              onClick={() => {
                                setSelectedTransfer(transfer)
                                setActionType("approve")
                              }}
                            >
                              <CheckCircle className="h-4 w-4" />
                            </Button>
                          </PermissionGuard>
                        )}
                        {transfer.status === "approved" && (
                          <PermissionGuard permission="inventory.transfer.ship">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-blue-600"
                              onClick={() => {
                                setSelectedTransfer(transfer)
                                setActionType("ship")
                              }}
                            >
                              <Truck className="h-4 w-4" />
                            </Button>
                          </PermissionGuard>
                        )}
                        {(transfer.status === "shipped" || transfer.status === "approved") && (
                          <PermissionGuard permission="inventory.transfer.receive">
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-purple-600"
                              onClick={() => {
                                setSelectedTransfer(transfer)
                                setActionType("receive")
                              }}
                            >
                              <Package className="h-4 w-4" />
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

      {/* Action Dialogs */}
      <AlertDialog
        open={!!selectedTransfer && !!actionType}
        onOpenChange={(open) => !open && setSelectedTransfer(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {actionType === "approve" && "Approve Transfer"}
              {actionType === "ship" && "Ship Transfer"}
              {actionType === "receive" && "Receive Transfer"}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {actionType === "approve" && "Are you sure you want to approve this transfer?"}
              {actionType === "ship" && "Are you sure you want to mark this transfer as shipped?"}
              {actionType === "receive" && "Are you sure you want to mark this transfer as received?"}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={
                actionType === "approve" ? handleApprove :
                actionType === "ship" ? handleShip :
                handleReceive
              }
              className={
                actionType === "approve" ? "bg-green-600 hover:bg-green-700" :
                actionType === "ship" ? "bg-blue-600 hover:bg-blue-700" :
                "bg-purple-600 hover:bg-purple-700"
              }
            >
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