"use client"

import { useParams } from "next/navigation"
import { PriceListForm } from "@/components/catalog/price-list-form"
import { usePriceList } from "@/features/catalog/hooks"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditPriceListPage() {
  const params = useParams()
  const id = params.id as string

  const { data: priceList, isLoading } = usePriceList(id)

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-2xl">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      </div>
    )
  }

  if (!priceList) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Price list not found.
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Price List</h1>
        <p className="text-muted-foreground">
          Update price list details for {priceList.name}.
        </p>
      </div>

      <PriceListForm initialData={priceList} isEditing />
    </div>
  )
}