import { AlertList } from "@/components/inventory/low-stock-alerts"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Low Stock Alerts | Inventory",
  description: "View and resolve low stock alerts",
}

export default function AlertsPage() {
  return <AlertList />
}
