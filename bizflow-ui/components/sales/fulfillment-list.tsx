"use client"

import { useRouter } from "next/navigation"
import { Package, Eye, Truck, CheckCircle, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useOrder, useFulfillments, useShipFulfillment, useDeliverFulfillment } from "@/features/sales/hooks"
import { FULFILLMENT_STATUS_COLORS, SALES_ROUTES } from "@/features/sales/constants"
import { cn, formatDate } from "@/lib"

interface FulfillmentListProps {
  className?: string
  orderId?: string
}

export function FulfillmentList({ className, orderId }: FulfillmentListProps) {
  const router = useRouter()

  // Fulfillments are read off the order detail response — SalesOrderDetailResponse
  // already includes `fulfillments: OrderFulfillmentResponse[]`. There is no
  // standalone fulfillments-list endpoint on salesApi.fulfillments (it only
  // exposes create/ship/deliver), so this component requires an orderId.
  const { data: order, isLoading: isOrderLoading, isError: isOrderError } = useOrder(orderId || "")
  const { data: listData, isLoading: isListLoading, isError: isListError } = useFulfillments(
    {},
    { enabled: !orderId },
  )

  const shipMutation = useShipFulfillment()
  const deliverMutation = useDeliverFulfillment()

  const fulfillments = orderId ? order?.fulfillments || [] : listData?.items || []
  const isLoading = orderId ? isOrderLoading : isListLoading
  const isError = orderId ? isOrderError : isListError

  const handleShip = (fulfillmentId: string) => {
    shipMutation.mutate({ fulfillmentId, trackingNumber: null })
  }

  const handleDeliver = (fulfillmentId: string) => {
    deliverMutation.mutate({ fulfillmentId })
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load fulfillments.
      </div>
    )
  }

  if (fulfillments.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
        <Package className="h-8 w-8 text-muted-foreground/50" />
        <h4 className="mt-2 text-sm font-medium">No fulfillments</h4>
        <p className="text-xs text-muted-foreground">No fulfillments for this order</p>
      </div>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Fulfillment #</TableHead>
              <TableHead>Warehouse</TableHead>
              <TableHead>Items</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Date</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {fulfillments.map((fulfillment) => {
              const statusColor = FULFILLMENT_STATUS_COLORS[fulfillment.status] || "bg-gray-100 text-gray-700"

              return (
                <TableRow key={fulfillment.id}>
                  <TableCell className="font-medium">{fulfillment.fulfillment_number}</TableCell>
                  <TableCell>{fulfillment.warehouse_name || fulfillment.warehouse_id.slice(0, 8)}</TableCell>
                  <TableCell>{fulfillment.items?.length || 0}</TableCell>
                  <TableCell>
                    <Badge className={cn("text-xs", statusColor)}>
                      {fulfillment.status.replace("_", " ")}
                    </Badge>
                  </TableCell>
                  <TableCell>{formatDate(fulfillment.created_at)}</TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      {fulfillment.status === "processing" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-blue-600 hover:text-blue-700 hover:bg-blue-50"
                          onClick={() => handleShip(fulfillment.id)}
                        >
                          <Truck className="mr-1 h-4 w-4" />
                          Ship
                        </Button>
                      )}
                      {fulfillment.status === "shipped" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-green-600 hover:text-green-700 hover:bg-green-50"
                          onClick={() => handleDeliver(fulfillment.id)}
                        >
                          <CheckCircle className="mr-1 h-4 w-4" />
                          Deliver
                        </Button>
                      )}
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon" className="h-8 w-8">
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => router.push(SALES_ROUTES.FULFILLMENT_DETAIL(fulfillment.id))}>
                            <Eye className="mr-2 h-4 w-4" />
                            View
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}