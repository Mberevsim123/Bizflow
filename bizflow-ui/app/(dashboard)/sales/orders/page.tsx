"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { OrderList } from "@/components/sales/order-list"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function OrdersPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Orders</h1>
          <p className="text-muted-foreground">
            Manage sales orders and track fulfillment.
          </p>
        </div>
        <Button asChild>
          <Link href={SALES_ROUTES.ORDER_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Order
          </Link>
        </Button>
      </div>

      <OrderList />
    </div>
  )
}