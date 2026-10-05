"use client"

import { useRouter, useSearchParams } from "next/navigation"
import { ArrowLeft, Package } from "lucide-react"
import { StockAdjustmentForm } from "@/components/inventory/stock-adjustment-form"
import { Button } from "@/components/ui/button"
import { EnterprisePage } from "@/components/shared/enterprise-ui"
import { InventoryPageHeader } from "@/components/inventory/inventory-ui"

export default function AdjustStockPage() {
  const router = useRouter()
  const searchParams = useSearchParams()

  const defaultValues = {
    product_id: searchParams.get("product_id") || "",
    warehouse_id: searchParams.get("warehouse_id") || "",
  }

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Adjust Stock"
        description="Increase or decrease on-hand stock for a product and warehouse."
        icon={Package}
        actions={
          <Button variant="outline" onClick={() => router.push("/inventory/balances")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Balances
          </Button>
        }
      />

      <StockAdjustmentForm
        defaultValues={defaultValues}
        onSuccess={() => router.push("/inventory/balances")}
        onCancel={() => router.push("/inventory/balances")}
      />
    </EnterprisePage>
  )
}
