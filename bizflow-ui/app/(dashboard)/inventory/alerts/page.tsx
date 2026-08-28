import { AlertList } from "@/components/inventory/low-stock-alerts"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Low Stock Alerts | Inventory",
  description: "View and resolve low stock alerts",
}

export default function AlertsPage() {
  return (
    <div className="container mx-auto py-6">
      <AlertList />
    </div>
  )
}