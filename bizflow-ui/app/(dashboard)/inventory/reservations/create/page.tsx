"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft, PackageCheck } from "lucide-react"
import { ReservationForm } from "@/components/inventory/reservation-form"
import { Button } from "@/components/ui/button"
import { EnterprisePage } from "@/components/shared/enterprise-ui"
import { InventoryPageHeader } from "@/components/inventory/inventory-ui"

export default function CreateReservationPage() {
  const router = useRouter()

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Create Reservation"
        description="Reserve stock for a committed order, transfer, or operational reference."
        icon={PackageCheck}
        actions={
          <Button variant="outline" onClick={() => router.push("/inventory/reservations")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Reservations
          </Button>
        }
      />

      <ReservationForm
        onSuccess={() => router.push("/inventory/reservations")}
        onCancel={() => router.push("/inventory/reservations")}
      />
    </EnterprisePage>
  )
}
