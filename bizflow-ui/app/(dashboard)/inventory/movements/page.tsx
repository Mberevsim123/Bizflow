import { MovementList } from "@/components/inventory/movement-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory Movements | Inventory",
  description: "Inventory movements",
}

export default function MovementsPage() {
  return <MovementList />
}
