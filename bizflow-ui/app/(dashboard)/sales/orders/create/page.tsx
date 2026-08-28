"use client"

import { OrderForm } from "@/components/sales/order-form"

export default function CreateOrderPage() {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Order</h1>
        <p className="text-muted-foreground">
          Create a new sales order.
        </p>
      </div>

      <OrderForm />
    </div>
  )
}