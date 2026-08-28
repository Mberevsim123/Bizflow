import { CountList } from "@/components/inventory/count-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory Counts | Inventory",
  description: "Manage inventory counting cycles",
}

export default function CountsPage() {
  return (
    <div className="container mx-auto py-6">
      <CountList />
    </div>
  )
}