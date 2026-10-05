import type { Metadata } from "next"

import { SalesDashboard } from "@/components/sales/sales-dashboard"

export const metadata: Metadata = {
  title: "Sales | BizFlow",
  description: "Sales workspace",
}

export default function SalesPage() {
  return <SalesDashboard />
}
