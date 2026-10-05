import { InventoryDashboard } from "@/components/inventory/inventory-dashboard"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory | BizFlow",
  description: "Inventory workspace",
}

export default function InventoryPage() {
  return <InventoryDashboard />
}
