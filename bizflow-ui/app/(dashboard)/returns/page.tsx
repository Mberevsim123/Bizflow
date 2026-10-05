"use client"

import { RotateCcw } from "lucide-react"
import type { Route } from "next"
import { CustomerPlaceholderPage } from "@/components/customer/customer-placeholder-page"

export default function ReturnsPage() {
  return (
    <CustomerPlaceholderPage
      title="Returns"
      description="Review return and refund activity for your purchases."
      icon={RotateCcw}
      primaryLabel="View Orders"
      primaryHref={"/orders" as Route}
    />
  )
}
