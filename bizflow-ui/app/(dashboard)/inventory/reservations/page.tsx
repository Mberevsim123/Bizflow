import { ReservationList } from "@/components/inventory/reservation-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Stock Reservations | Inventory",
  description: "Stock reservations",
}

export default function ReservationsPage() {
  return <ReservationList />
}
