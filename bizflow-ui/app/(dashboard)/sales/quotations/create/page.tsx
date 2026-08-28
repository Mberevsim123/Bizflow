"use client"

import { QuotationForm } from "@/components/sales/quotation-form"

export default function CreateQuotationPage() {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Quotation</h1>
        <p className="text-muted-foreground">
          Create a new customer quotation.
        </p>
      </div>

      <QuotationForm />
    </div>
  )
}