import { TransferList } from "@/components/inventory/transfer-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Stock Transfers | Inventory",
  description: "Stock transfers",
}

export default function TransfersPage() {
  return <TransferList />
}
