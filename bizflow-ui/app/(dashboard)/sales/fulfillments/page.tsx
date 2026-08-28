"use client"

import { FulfillmentList } from "@/components/sales/fulfillment-list"

export default function FulfillmentsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Fulfillments</h1>
        <p className="text-muted-foreground">
          Manage order fulfillments and shipments.
        </p>
      </div>

      <FulfillmentList />
    </div>
  )
}