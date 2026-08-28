import { StockBalanceList } from "@/components/inventory/stock-balance-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Stock Balances | Inventory",
  description: "View current inventory levels across warehouses",
}

export default function StockBalancesPage() {
  return (
    <div className="container mx-auto py-6">
      <StockBalanceList />
    </div>
  )
}