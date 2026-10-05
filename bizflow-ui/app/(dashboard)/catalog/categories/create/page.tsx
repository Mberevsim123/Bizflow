"use client"

import { useSearchParams } from "next/navigation"
import { CategoryForm } from "@/components/catalog/category-form"
import { EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { FolderPlus } from "lucide-react"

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
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Create Category"
        description="Create a taxonomy node for organizing products, navigation, and reporting."
        icon={FolderPlus}
      />

      <CategoryForm
        categories={categories}
        defaultParentId={parentId}
      />
    </EnterprisePage>
  )
}
