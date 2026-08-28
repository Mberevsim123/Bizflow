"use client"

import { SupplierForm } from "@/components/crm/supplier-form"

export default function CreateSupplierPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Supplier</h1>
        <p className="text-muted-foreground">
          Add a new supplier to your CRM.
        </p>
      </div>

      <SupplierForm />
    </div>
  )
}