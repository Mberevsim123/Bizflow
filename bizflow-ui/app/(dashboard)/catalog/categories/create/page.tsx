"use client"

import { useSearchParams } from "next/navigation"
import { CategoryForm } from "@/components/catalog/category-form"
import { useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"

export default function CreateCategoryPage() {
  const searchParams = useSearchParams()
  const parentId = searchParams.get("parent")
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
        <h1 className="text-3xl font-bold tracking-tight">Create Category</h1>
        <p className="text-muted-foreground">
          Create a new category to organize your products.
        </p>
      </div>

      <CategoryForm
        categories={categories}
        initialData={parentId ? { parent_id: parentId } as any : undefined}
      />
    </div>
  )
}