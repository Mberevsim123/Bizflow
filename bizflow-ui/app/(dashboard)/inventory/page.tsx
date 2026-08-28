import { InventoryDashboard } from "@/components/inventory/inventory-dashboard"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory Dashboard | BizFlow",
  description: "Overview of your inventory across all warehouses",
}

export default function InventoryPage() {
  return (
    <div className="container mx-auto py-6">
      <InventoryDashboard />
    </div>
  )
}