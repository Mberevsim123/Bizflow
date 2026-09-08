"use client"

import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeft, Package, Truck } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useFulfillment, useShipFulfillment, useDeliverFulfillment } from "@/features/sales/hooks"
import { FULFILLMENT_STATUS_COLORS, SALES_ROUTES } from "@/features/sales/constants"
import { cn, formatDate } from "@/lib"

export default function FulfillmentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { data: fulfillment, isLoading, isError } = useFulfillment(id)
  const shipMutation = useShipFulfillment()
  const deliverMutation = useDeliverFulfillment()

  if (isLoading) return <Skeleton className="h-64 w-full" />
  if (isError || !fulfillment) return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Fulfillment not found.</div>

  const statusColor = FULFILLMENT_STATUS_COLORS[fulfillment.status]
  const isPending = shipMutation.isPending || deliverMutation.isPending

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <Button variant="ghost" size="icon" asChild>
            <Link href={SALES_ROUTES.FULFILLMENTS} aria-label="Back to fulfillments"><ArrowLeft className="h-4 w-4" /></Link>
          </Button>
          <div>
            <h1 className="text-3xl font-bold tracking-tight">{fulfillment.fulfillment_number}</h1>
            <p className="text-muted-foreground">Order {fulfillment.order_id.slice(0, 8)}</p>
          </div>
        </div>
        <div className="flex gap-2">
          {fulfillment.status === "processing" && <Button onClick={() => shipMutation.mutate({ fulfillmentId: id })} disabled={isPending}><Truck className="mr-2 h-4 w-4" />Ship</Button>}
          {fulfillment.status === "shipped" && <Button onClick={() => deliverMutation.mutate({ fulfillmentId: id })} disabled={isPending}><Package className="mr-2 h-4 w-4" />Deliver</Button>}
        </div>
      </div>
      <Card>
        <CardHeader><CardTitle className="flex items-center gap-3">Fulfillment details <Badge className={cn(statusColor)}>{fulfillment.status.replace("_", " ")}</Badge></CardTitle></CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2">
          <div><p className="text-sm font-medium">Warehouse</p><p className="text-sm text-muted-foreground">{fulfillment.warehouse_name || fulfillment.warehouse_id}</p></div>
          <div><p className="text-sm font-medium">Shipping method</p><p className="text-sm text-muted-foreground">{fulfillment.shipping_method || "Not provided"}</p></div>
          <div><p className="text-sm font-medium">Created</p><p className="text-sm text-muted-foreground">{formatDate(fulfillment.created_at)}</p></div>
          <div><p className="text-sm font-medium">Tracking number</p><p className="text-sm text-muted-foreground">{fulfillment.tracking_number || "Not provided"}</p></div>
          {fulfillment.notes && <div className="sm:col-span-2"><p className="text-sm font-medium">Notes</p><p className="whitespace-pre-wrap text-sm text-muted-foreground">{fulfillment.notes}</p></div>}
        </CardContent>
      </Card>
    </div>
  )
}
