"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Plus, RefreshCw, Eye, CheckCircle, XCircle } from "lucide-react"
import { format } from "date-fns"
import { useMovements, useApproveMovement, useRejectMovement } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { MOVEMENT_TYPES, MOVEMENT_STATUSES, MOVEMENT_STATUS_COLORS } from "@/features/inventory/constants"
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
import { Input } from "@/components/ui/input"

interface MovementListProps {
  className?: string
}

export function MovementList({ className }: MovementListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [movementType, setMovementType] = useState<string>("")
  const [statusFilter, setStatusFilter] = useState<string>("")
  const [selectedMovement, setSelectedMovement] = useState<any>(null)
  const [actionType, setActionType] = useState<"approve" | "reject" | null>(null)
  const [rejectReason, setRejectReason] = useState("")

  const { data, isLoading, error, refetch } = useMovements({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    movement_type: movementType || undefined,
    status: statusFilter || undefined,
  })

  const movements = data?.items || []

  const approveMovement = useApproveMovement()
  const rejectMovement = useRejectMovement()

  const handleApprove = () => {
    if (!selectedMovement) return
    approveMovement.mutate(
      { movementId: selectedMovement.id, approvedBy: "current-user-id" },
      {
        onSuccess: () => {
          setSelectedMovement(null)
          setActionType(null)
          refetch()
        },
      }
    )
  }

  const handleReject = () => {
    if (!selectedMovement) return
    rejectMovement.mutate(
      { movementId: selectedMovement.id, reason: rejectReason || "No reason provided" },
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
        <p className="text-destructive">Failed to load movements</p>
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
          <h2 className="text-2xl font-bold">Inventory Movements</h2>
          <p className="text-muted-foreground">Track all inventory movements across warehouses</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.movement.create">
            <Button onClick={() => router.push("/inventory/movements/create")}>
              <Plus className="mr-2 h-4 w-4" />
              Create Movement
            </Button>
          </PermissionGuard>
          <Button variant="outline" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <Select value={movementType} onValueChange={setMovementType}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Movement Type" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">All Types</SelectItem>
            {MOVEMENT_TYPES.map((type) => (
              <SelectItem key={type.value} value={type.value}>
                {type.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-[150px]">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">All Status</SelectItem>
            {MOVEMENT_STATUSES.map((status) => (
              <SelectItem key={status.value} value={status.value}>
                {status.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {movements.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground">No movements found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Type</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Items</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {movements.map((movement) => {
                const statusColor = MOVEMENT_STATUS_COLORS[movement.status] || "bg-gray-100 text-gray-700"
                const typeLabel = MOVEMENT_TYPES.find((t) => t.value === movement.movement_type)?.label || movement.movement_type

                return (
                  <TableRow key={movement.id}>
                    <TableCell>
                      <Badge variant="outline">{typeLabel}</Badge>
                    </TableCell>
                    <TableCell>{movement.warehouse_name || "Unknown"}</TableCell>
                    <TableCell>{movement.items?.length || 0} items</TableCell>
                    <TableCell>
                      {movement.movement_date ? format(new Date(movement.movement_date), "MMM d, yyyy") : "-"}
                    </TableCell>
                    <TableCell>
                      <Badge className={statusColor}>{movement.status}</Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button variant="ghost" size="icon">
                          <Eye className="h-4 w-4" />
                        </Button>
                        {movement.status === "pending" && (
                          <>
                            <PermissionGuard permission="inventory.movement.approve">
                              <Button
                                variant="ghost"
                                size="icon"
                                className="text-green-600"
                                onClick={() => {
                                  setSelectedMovement(movement)
                                  setActionType("approve")
                                }}
                              >
                                <CheckCircle className="h-4 w-4" />
                              </Button>
                            </PermissionGuard>
                            <PermissionGuard permission="inventory.movement.reject">
                              <Button
                                variant="ghost"
                                size="icon"
                                className="text-red-600"
                                onClick={() => {
                                  setSelectedMovement(movement)
                                  setActionType("reject")
                                }}
                              >
                                <XCircle className="h-4 w-4" />
                              </Button>
                            </PermissionGuard>
                          </>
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

      {/* Approve Dialog */}
      <AlertDialog
        open={actionType === "approve" && !!selectedMovement}
        onOpenChange={(open) => !open && setSelectedMovement(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Approve Movement</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to approve this inventory movement?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleApprove} className="bg-green-600 hover:bg-green-700">
              {approveMovement.isPending ? "Approving..." : "Approve"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Reject Dialog */}
      <AlertDialog
        open={actionType === "reject" && !!selectedMovement}
        onOpenChange={(open) => !open && setSelectedMovement(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Reject Movement</AlertDialogTitle>
            <AlertDialogDescription>
              Please provide a reason for rejecting this movement.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="py-4">
            <Input
              placeholder="Rejection reason"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
            />
          </div>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleReject} className="bg-red-600 hover:bg-red-700">
              {rejectMovement.isPending ? "Rejecting..." : "Reject"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}