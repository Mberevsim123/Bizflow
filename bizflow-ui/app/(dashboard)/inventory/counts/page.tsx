import { CountList } from "@/components/inventory/count-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Inventory Counts | Inventory",
  description: "Inventory counts",
}

export default function CountsPage() {
  return <CountList />
}
