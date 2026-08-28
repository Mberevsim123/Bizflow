"use client"

import { InvoiceList } from "@/components/sales/invoice-list"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function InvoicesPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Invoices</h1>
        <p className="text-muted-foreground">
          Manage invoices and track payments.
        </p>
      </div>

      <InvoiceList />
    </div>
  )
}