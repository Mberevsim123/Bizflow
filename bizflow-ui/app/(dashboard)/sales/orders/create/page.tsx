"use client"

import { OrderForm } from "@/components/sales/order-form"
import { EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { ShoppingCart } from "lucide-react"

export default function CreateOrderPage() {
  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Create Order"
        description="Create a sales order with customer, items, pricing, and fulfillment terms."
        icon={ShoppingCart}
      />

      <OrderForm />
    </EnterprisePage>
  )
}
