"use client"

import { ProductForm } from "@/components/catalog/product-form"
import { EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { PackagePlus } from "lucide-react"

export default function CreateProductPage() {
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
        title="Create Product"
        description="Create a catalog record with identity, classification, compliance, and inventory policy ready for review."
        icon={PackagePlus}
      />

      <ProductForm categories={categories} />
    </EnterprisePage>
  )
}
