"use client"

import { Button } from "@/components/ui/button"
import { Plus, ShoppingCart } from "lucide-react"
import Link from "next/link"
import { OrderList } from "@/components/sales/order-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function OrdersPage() {
  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Orders"
        description="Manage sales orders and fulfillment progress."
        icon={ShoppingCart}
        actions={
          <Button asChild>
            <Link href={SALES_ROUTES.ORDER_CREATE}>
              <Plus className="mr-2 h-4 w-4" />
              New Order
            </Link>
          </Button>
        }
      />

      <EnterpriseSection>
        <OrderList />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
