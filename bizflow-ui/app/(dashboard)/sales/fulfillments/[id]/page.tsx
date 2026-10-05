"use client"

import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeft, Package, Truck } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseErrorState,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
} from "@/components/shared/enterprise-ui"
import { useDeliverFulfillment, useFulfillment, useShipFulfillment } from "@/features/sales/hooks"
import { SALES_ROUTES } from "@/features/sales/constants"
import { formatDate } from "@/lib"

export default function FulfillmentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { data: fulfillment, isLoading, isError, refetch } = useFulfillment(id)
  const shipMutation = useShipFulfillment()
  const deliverMutation = useDeliverFulfillment()
  const isPending = shipMutation.isPending || deliverMutation.isPending

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-56 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !fulfillment) {
    return <EnterpriseErrorState title="Fulfillment not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales Fulfillment"
        title={fulfillment.fulfillment_number}
        description={`Order ${fulfillment.order_id.slice(0, 8)}`}
        icon={Package}
        actions={
          <>
            {fulfillment.status === "processing" && (
              <Button onClick={() => shipMutation.mutate({ fulfillmentId: id })} disabled={isPending}>
                <Truck className="mr-2 h-4 w-4" />
                Ship
              </Button>
            )}
            {fulfillment.status === "shipped" && (
              <Button onClick={() => deliverMutation.mutate({ fulfillmentId: id })} disabled={isPending}>
                <Package className="mr-2 h-4 w-4" />
                Deliver
              </Button>
            )}
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <EnterpriseStatusBadge status={fulfillment.status} />
        <Button variant="ghost" className="w-fit px-0" asChild>
          <Link href={SALES_ROUTES.FULFILLMENTS}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Fulfillments
          </Link>
        </Button>
      </div>

      <EnterpriseSection title="Fulfillment Details" icon={Package} className="border bg-background p-4">
        <dl className="grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Warehouse</dt>
            <dd className="mt-1 text-sm">{fulfillment.warehouse_name || fulfillment.warehouse_id}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Shipping Method</dt>
            <dd className="mt-1 text-sm">{fulfillment.shipping_method || "Not provided"}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Created</dt>
            <dd className="mt-1 text-sm">{formatDate(fulfillment.created_at)}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Tracking Number</dt>
            <dd className="mt-1 text-sm">{fulfillment.tracking_number || "Not provided"}</dd>
          </div>
          {fulfillment.notes && (
            <div className="sm:col-span-2">
              <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Notes</dt>
              <dd className="mt-1 whitespace-pre-wrap text-sm">{fulfillment.notes}</dd>
            </div>
          )}
        </dl>
      </EnterpriseSection>
    </EnterprisePage>
  )
}
