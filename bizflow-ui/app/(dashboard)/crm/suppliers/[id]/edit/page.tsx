"use client"

import { useParams } from "next/navigation"
import { SupplierForm } from "@/components/crm/supplier-form"
import { useSupplier } from "@/features/crm/hooks"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditSupplierPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const { data: supplier, isLoading, isError } = useSupplier(id)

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

  if (isError || !supplier) {
    return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Supplier not found.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Supplier</h1>
        <p className="text-muted-foreground">Update details for {supplier.display_name}.</p>
      </div>
      <SupplierForm initialData={supplier} isEditing />
    </div>
  )
}
