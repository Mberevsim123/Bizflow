"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { Plus, Eye, CheckCircle, XCircle } from "lucide-react"
import { format } from "date-fns"
import { RESERVATION_STATUSES, RESERVATION_STATUS_COLORS } from "@/features/inventory/constants"
import type { StockReservationStatus } from "@/features/inventory/types"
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
import { Input } from "@/components/ui/input"

// Define the reservation type locally since we're using placeholder data
interface PlaceholderReservation {
  id: string
  product_name?: string
  product_sku?: string
  warehouse_name?: string
  reference_type: string
  reference_id: string
  quantity: number
  quantity_fulfilled: number
  status: StockReservationStatus
  expires_at: string | null
}

interface ReservationListProps {
  className?: string
  reservations?: PlaceholderReservation[]
  isLoading?: boolean
  onFulfill?: (id: string, quantity: number) => void
  onCancel?: (id: string) => void
}

export function ReservationList({
  className,
  reservations = [],
  isLoading = false,
  onFulfill,
  onCancel,
}: ReservationListProps) {
  const router = useRouter()
  const [selectedReservation, setSelectedReservation] = useState<PlaceholderReservation | null>(null)
  const [actionType, setActionType] = useState<"fulfill" | "cancel" | null>(null)
  const [fulfillQuantity, setFulfillQuantity] = useState(0)

  // Helper function to get status color with type safety
  const getStatusColor = (status: StockReservationStatus): string => {
    return RESERVATION_STATUS_COLORS[status] || "bg-gray-100 text-gray-700 border-gray-200"
  }

  // Helper function to get status label
  const getStatusLabel = (status: StockReservationStatus): string => {
    const found = RESERVATION_STATUSES.find((s) => s.value === status)
    return found?.label || status
  }

  const handleFulfill = () => {
    if (!selectedReservation || !onFulfill) return
    onFulfill(selectedReservation.id, fulfillQuantity || selectedReservation.quantity)
    setSelectedReservation(null)
    setActionType(null)
    setFulfillQuantity(0)
  }

  const handleCancel = () => {
    if (!selectedReservation || !onCancel) return
    onCancel(selectedReservation.id)
    setSelectedReservation(null)
    setActionType(null)
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold">Stock Reservations</h2>
          <p className="text-muted-foreground">Manage stock reservations for orders and transfers</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.reservation.create">
            <Button onClick={() => router.push("/inventory/reservations/create" as Route)}>
              <Plus className="mr-2 h-4 w-4" />
              Create Reservation
            </Button>
          </PermissionGuard>
        </div>
      </div>

      {reservations.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground">No reservations found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Reference</TableHead>
                <TableHead>Quantity</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Expires</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {reservations.map((reservation) => {
                const statusColor = getStatusColor(reservation.status)
                const statusLabel = getStatusLabel(reservation.status)

                return (
                  <TableRow key={reservation.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{reservation.product_name || "Unknown"}</p>
                        {reservation.product_sku && (
                          <p className="text-xs text-muted-foreground">SKU: {reservation.product_sku}</p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{reservation.warehouse_name || "Unknown"}</TableCell>
                    <TableCell>
                      <code className="text-xs bg-muted px-2 py-1 rounded">
                        {reservation.reference_type}: {reservation.reference_id?.slice(0, 8)}...
                      </code>
                    </TableCell>
                    <TableCell>
                      <div>
                        <p>{reservation.quantity}</p>
                        {reservation.quantity_fulfilled > 0 && (
                          <p className="text-xs text-muted-foreground">
                            {reservation.quantity_fulfilled} fulfilled
                          </p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge className={statusColor}>{statusLabel}</Badge>
                    </TableCell>
                    <TableCell>
                      {reservation.expires_at ? format(new Date(reservation.expires_at), "MMM d, yyyy") : "Never"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button variant="ghost" size="icon">
                          <Eye className="h-4 w-4" />
                        </Button>
                        {(reservation.status === "pending" || reservation.status === "confirmed") && (
                          <>
                            <PermissionGuard permission="inventory.reservation.fulfill">
                              <Button
                                variant="ghost"
                                size="icon"
                                className="text-green-600"
                                onClick={() => {
                                  setSelectedReservation(reservation)
                                  setActionType("fulfill")
                                  setFulfillQuantity(reservation.quantity - reservation.quantity_fulfilled)
                                }}
                              >
                                <CheckCircle className="h-4 w-4" />
                              </Button>
                            </PermissionGuard>
                            <PermissionGuard permission="inventory.reservation.cancel">
                              <Button
                                variant="ghost"
                                size="icon"
                                className="text-red-600"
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
        </div>
      )}

      {/* Fulfill Dialog */}
      <AlertDialog
        open={actionType === "fulfill" && !!selectedReservation}
        onOpenChange={(open) => !open && setSelectedReservation(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Fulfill Reservation</AlertDialogTitle>
            <AlertDialogDescription>
              How many units would you like to fulfill?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="py-4">
            <Input
              type="number"
              placeholder="Quantity to fulfill"
              value={fulfillQuantity}
              onChange={(e) => setFulfillQuantity(parseInt(e.target.value) || 0)}
              max={selectedReservation?.quantity ? selectedReservation.quantity - selectedReservation.quantity_fulfilled : 0}
            />
            <p className="mt-2 text-sm text-muted-foreground">
              Available: {selectedReservation?.quantity ? selectedReservation.quantity - selectedReservation.quantity_fulfilled : 0} units
            </p>
          </div>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleFulfill} className="bg-green-600 hover:bg-green-700">
              Fulfill
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Cancel Dialog */}
      <AlertDialog
        open={actionType === "cancel" && !!selectedReservation}
        onOpenChange={(open) => !open && setSelectedReservation(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Cancel Reservation</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to cancel this reservation?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleCancel} className="bg-red-600 hover:bg-red-700">
              Cancel Reservation
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}