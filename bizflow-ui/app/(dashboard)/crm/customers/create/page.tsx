"use client"

import { CustomerForm } from "@/components/crm/customer-form"

export default function CreateCustomerPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Customer</h1>
        <p className="text-muted-foreground">
          Add a new customer to your CRM.
        </p>
      </div>

      <CustomerForm />
    </div>
  )
}