import { ReservationList } from "@/components/inventory/reservation-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Stock Reservations | Inventory",
  description: "Manage stock reservations for orders and transfers",
}

export default function ReservationsPage() {
  return (
    <div className="container mx-auto py-6">
      <ReservationList />
    </div>
  )
}