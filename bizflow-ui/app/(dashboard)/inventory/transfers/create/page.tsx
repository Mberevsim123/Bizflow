"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft, Truck } from "lucide-react"
import { TransferForm } from "@/components/inventory/transfer-form"
import { Button } from "@/components/ui/button"
import { EnterprisePage } from "@/components/shared/enterprise-ui"
import { InventoryPageHeader } from "@/components/inventory/inventory-ui"

export default function CreateTransferPage() {
  const router = useRouter()

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Create Transfer"
        description="Transfer stock between warehouses with approval, shipment, and receipt tracking."
        icon={Truck}
        actions={
          <Button variant="outline" onClick={() => router.push("/inventory/transfers")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Transfers
          </Button>
        }
      />

      <TransferForm
        onSuccess={() => router.push("/inventory/transfers")}
        onCancel={() => router.push("/inventory/transfers")}
      />
    </EnterprisePage>
  )
}
