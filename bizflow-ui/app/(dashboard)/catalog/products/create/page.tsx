"use client"

import { ProductForm } from "@/components/catalog/product-form"
import { useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"

export default function CreateProductPage() {
  const { currentOrganization } = useOrganizationStore()

  const { data: categoriesData } = useCategories(
    currentOrganization?.id || "",
    1,
    100
  )
  const categories = categoriesData?.items || []

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Product</h1>
        <p className="text-muted-foreground">
          Create a new product for your catalog.
        </p>
      </div>

      <ProductForm categories={categories} />
    </div>
  )
}