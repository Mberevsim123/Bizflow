"use client"

import { useParams } from "next/navigation"
import { CategoryForm } from "@/components/catalog/category-form"
import { EnterpriseErrorState, EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useCategories, useCategory } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"
import { FolderPen } from "lucide-react"

export default function EditCategoryPage() {
  const params = useParams()
  const id = params.id as string
  const { currentOrganization } = useOrganizationStore()

  const { data: category, isLoading, refetch } = useCategory(id)
  const { data: categoriesData } = useCategories(currentOrganization?.id || "", 1, 100, true)
  const categories = categoriesData?.items || []

  if (isLoading) {
    return (
      <EnterprisePage className="max-w-5xl">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      </EnterprisePage>
    )
  }

  if (!category) {
    return <EnterpriseErrorState title="Category not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Edit Category"
        description={`Update taxonomy, visibility, and merchandising metadata for ${category.name}.`}
        icon={FolderPen}
      />

      <CategoryForm initialData={category} categories={categories} isEditing />
    </EnterprisePage>
  )
}
