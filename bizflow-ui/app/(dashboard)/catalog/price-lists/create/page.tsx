"use client"

import { PriceListForm } from "@/components/catalog/price-list-form"

export default function CreatePriceListPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Price List</h1>
        <p className="text-muted-foreground">
          Create a new price list for your products.
        </p>
      </div>

      <PriceListForm />
    </div>
  )
}