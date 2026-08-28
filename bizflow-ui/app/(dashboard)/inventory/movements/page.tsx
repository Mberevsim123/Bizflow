import { MovementList } from "@/components/inventory/movement-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory Movements | Inventory",
  description: "Track all inventory movements across warehouses",
}

export default function MovementsPage() {
  return (
    <div className="container mx-auto py-6">
      <MovementList />
    </div>
  )
}