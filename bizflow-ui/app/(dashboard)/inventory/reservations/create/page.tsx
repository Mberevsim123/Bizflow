"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { ReservationForm } from "@/components/inventory/reservation-form"
import { Button } from "@/components/ui/button"

export default function CreateReservationPage() {
  const router = useRouter()

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/inventory/reservations")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Reservation</h1>
          <p className="text-muted-foreground">Reserve stock for an order or transfer</p>
        </div>
      </div>

      <ReservationForm
        onSuccess={() => router.push("/inventory/reservations")}
        onCancel={() => router.push("/inventory/reservations")}
      />
    </div>
  )
}