"use client"

import { useRouter, useSearchParams } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { StockAdjustmentForm } from "@/components/inventory/stock-adjustment-form"
import { Button } from "@/components/ui/button"

export default function AdjustStockPage() {
  const router = useRouter()
  const searchParams = useSearchParams()

  const defaultValues = {
    product_id: searchParams.get("product_id") || "",
    warehouse_id: searchParams.get("warehouse_id") || "",
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/inventory/balances")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Adjust Stock</h1>
          <p className="text-muted-foreground">Increase or decrease inventory for a product</p>
        </div>
      </div>

      <StockAdjustmentForm
        defaultValues={defaultValues}
        onSuccess={() => router.push("/inventory/balances")}
        onCancel={() => router.push("/inventory/balances")}
      />
    </div>
  )
}