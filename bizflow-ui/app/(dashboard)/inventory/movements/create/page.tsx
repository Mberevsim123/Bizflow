"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft, RotateCw } from "lucide-react"
import { MovementForm } from "@/components/inventory/movement-form"
import { Button } from "@/components/ui/button"
import { EnterprisePage } from "@/components/shared/enterprise-ui"
import { InventoryPageHeader } from "@/components/inventory/inventory-ui"

export default function CreateMovementPage() {
  const router = useRouter()

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Create Movement"
        description="Record inbound, outbound, shipment, receipt, or adjustment movement."
        icon={RotateCw}
        actions={
          <Button variant="outline" onClick={() => router.push("/inventory/movements")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Movements
          </Button>
        }
      />

      <MovementForm
        onSuccess={() => router.push("/inventory/movements")}
        onCancel={() => router.push("/inventory/movements")}
      />
    </EnterprisePage>
  )
}
