"use client"

import { useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { CheckCircle, ClipboardList, PackageCheck, Plus, RefreshCw, ShieldCheck, XCircle } from "lucide-react"
import { useCancelReservation, useFulfillReservation, useReservations } from "@/features/inventory/hooks"
import { RESERVATION_STATUSES } from "@/features/inventory/constants"
import type { StockReservation } from "@/features/inventory/types"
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

interface ReservationListProps {
  className?: string
}

export function ReservationList({ className }: ReservationListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [selectedReservation, setSelectedReservation] = useState<StockReservation | null>(null)
  const [actionType, setActionType] = useState<"fulfill" | "cancel" | null>(null)
  const [fulfillQuantity, setFulfillQuantity] = useState(0)

  const { data, isLoading, error, refetch } = useReservations({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    status: statusFilter === "all" ? undefined : statusFilter,
  })

  const reservations = useMemo(() => data?.items || [], [data?.items])
  const fulfillReservation = useFulfillReservation()
  const cancelReservation = useCancelReservation()

  const summary = useMemo(
    () =>
      reservations.reduce(
        (acc, reservation) => ({
          reserved: acc.reserved + reservation.quantity,
          fulfilled: acc.fulfilled + reservation.quantity_fulfilled,
          open: acc.open + (reservation.remaining_quantity ?? reservation.quantity - reservation.quantity_fulfilled),
          active: acc.active + (["pending", "confirmed", "partially_fulfilled"].includes(reservation.status) ? 1 : 0),
        }),
        { reserved: 0, fulfilled: 0, open: 0, active: 0 }
      ),
    [reservations]
  )

  const handleFulfill = () => {
    if (!selectedReservation) return
    fulfillReservation.mutate(
      { reservationId: selectedReservation.id, data: { quantity: fulfillQuantity } },
      {
        onSuccess: () => {
          setSelectedReservation(null)
          setActionType(null)
          setFulfillQuantity(0)
          refetch()
        },
      }
    )
  }

  const handleCancel = () => {
    if (!selectedReservation) return
    cancelReservation.mutate(selectedReservation.id, {
      onSuccess: () => {
        setSelectedReservation(null)
        setActionType(null)
        refetch()
      },
    })
  }

  if (isLoading) return <InventoryListSkeleton />

  if (error) {
    return <InventoryErrorState title="Failed to load stock reservations" onRetry={() => refetch()} />
  }

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Stock Reservations"
        description="Track committed stock and fulfillment progress for orders, transfers, and other references."
        icon={ShieldCheck}
        actions={
          <>
            <PermissionGuard permission="inventory.reservation.create">
              <Button onClick={() => router.push("/inventory/reservations/create" as Route)}>
                <Plus className="mr-2 h-4 w-4" />
                Create Reservation
              </Button>
            </PermissionGuard>
            <Button variant="outline" size="icon" aria-label="Refresh reservations" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Reservations" value={formatInventoryNumber(data?.total || 0)} icon={ClipboardList} />
        <InventoryMetricCard label="Active" value={formatInventoryNumber(summary.active)} icon={ShieldCheck} tone="info" />
        <InventoryMetricCard label="Open Units" value={formatInventoryNumber(summary.open)} icon={PackageCheck} tone="warning" />
        <InventoryMetricCard label="Fulfilled" value={formatInventoryNumber(summary.fulfilled)} icon={CheckCircle} tone="success" />
      </div>

      <InventorySectionCard
        title="Reservation Queue"
        icon={ClipboardList}
        action={
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-44">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {RESERVATION_STATUSES.map((status) => (
                <SelectItem key={status.value} value={status.value}>
                  {status.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        }
      >
        {reservations.length === 0 ? (
          <InventoryEmptyState
            icon={ShieldCheck}
            title="No stock reservations found"
            description="Create a reservation when inventory should be held for a committed reference."
            action={
              <PermissionGuard permission="inventory.reservation.create">
                <Button variant="outline" onClick={() => router.push("/inventory/reservations/create" as Route)}>
                  Create Reservation
                </Button>
              </PermissionGuard>
            }
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="min-w-56">Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Reference</TableHead>
                <TableHead>Reserved</TableHead>
                <TableHead>Remaining</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Expires</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {reservations.map((reservation) => {
                const remaining = reservation.remaining_quantity ?? reservation.quantity - reservation.quantity_fulfilled
                const canAct = ["pending", "confirmed", "partially_fulfilled"].includes(reservation.status)

                return (
                  <TableRow key={reservation.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{reservation.product_name || "Unknown product"}</p>
                        <p className="break-all font-mono text-xs text-muted-foreground">
                          {reservation.product_sku || reservation.product_id}
                        </p>
                      </div>
                    </TableCell>
                    <TableCell>{reservation.warehouse_name || reservation.warehouse_id}</TableCell>
                    <TableCell>
                      <div className="space-y-1">
                        <p className="text-sm">{formatInventoryLabel(reservation.reference_type)}</p>
                        <p className="font-mono text-xs text-muted-foreground">{reservation.reference_id.slice(0, 8)}</p>
                      </div>
                    </TableCell>
                    <TableCell>{formatInventoryNumber(reservation.quantity)}</TableCell>
                    <TableCell>{formatInventoryNumber(remaining)}</TableCell>
                    <TableCell>
                      <InventoryStatusBadge status={reservation.status} />
                    </TableCell>
                    <TableCell>{reservation.expires_at ? formatInventoryDate(reservation.expires_at) : EMPTY_VALUE}</TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        {canAct && (
                          <>
                            <PermissionGuard permission="inventory.reservation.fulfill">
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => {
                                  setSelectedReservation(reservation)
                                  setActionType("fulfill")
                                  setFulfillQuantity(Math.max(remaining, 0))
                                }}
                              >
                                Fulfill
                              </Button>
                            </PermissionGuard>
                            <PermissionGuard permission="inventory.reservation.cancel">
                              <Button
                                variant="ghost"
                                size="icon"
                                aria-label="Cancel reservation"
                                className="text-destructive"
                                onClick={() => {
                                  setSelectedReservation(reservation)
                                  setActionType("cancel")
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
        )}
      </InventorySectionCard>

      <AlertDialog
        open={actionType === "fulfill" && !!selectedReservation}
        onOpenChange={(open) => !open && setSelectedReservation(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Fulfill Reservation</AlertDialogTitle>
            <AlertDialogDescription>Enter the quantity to fulfill from the reserved stock.</AlertDialogDescription>
          </AlertDialogHeader>
          <div className="py-4">
            <Input
              type="number"
              min={1}
              value={fulfillQuantity}
              onChange={(event) => setFulfillQuantity(Number.parseInt(event.target.value, 10) || 0)}
            />
          </div>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleFulfill}>
              {fulfillReservation.isPending ? "Fulfilling..." : "Fulfill"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={actionType === "cancel" && !!selectedReservation}
        onOpenChange={(open) => !open && setSelectedReservation(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Cancel Reservation</AlertDialogTitle>
            <AlertDialogDescription>This will release any remaining reserved stock.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Keep Reservation</AlertDialogCancel>
            <AlertDialogAction onClick={handleCancel} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
              {cancelReservation.isPending ? "Cancelling..." : "Cancel Reservation"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
