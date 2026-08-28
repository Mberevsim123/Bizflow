"use client"

import { useParams } from "next/navigation"
import { ProductForm } from "@/components/catalog/product-form"
import { useProduct, useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditProductPage() {
  const params = useParams()
  const id = params.id as string
  const { currentOrganization } = useOrganizationStore()

  const { data: product, isLoading } = useProduct(id)
  const { data: categoriesData } = useCategories(
    currentOrganization?.id || "",
    1,
    100
  )
  const categories = categoriesData?.items || []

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

  if (!product) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Product not found.
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Product</h1>
        <p className="text-muted-foreground">
          Update product details for {product.name}.
        </p>
      </div>

      <ProductForm
        initialData={product}
        categories={categories}
        isEditing
      />
    </div>
  )
}