"use client"

import { useParams } from "next/navigation"
import { CustomerForm } from "@/components/crm/customer-form"
import { useCustomer } from "@/features/crm/hooks"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditCustomerPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const { data: customer, isLoading, isError } = useCustomer(id)

  if (isLoading) {
    return (
      <div className="max-w-2xl space-y-6">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      </div>
    )
  }

  if (isError || !customer) {
    return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Customer not found.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Customer</h1>
        <p className="text-muted-foreground">Update details for {customer.display_name}.</p>
      </div>
      <CustomerForm initialData={customer} isEditing />
    </div>
  )
}
