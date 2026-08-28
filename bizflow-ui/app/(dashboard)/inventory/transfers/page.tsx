import { TransferList } from "@/components/inventory/transfer-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Stock Transfers | Inventory",
  description: "Manage stock transfers between warehouses",
}

export default function TransfersPage() {
  return (
    <div className="container mx-auto py-6">
      <TransferList />
    </div>
  )
}