"use client"

import { useParams } from "next/navigation"
import { ProductForm } from "@/components/catalog/product-form"
import { EnterpriseErrorState, EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useProduct, useCategories } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"
import { PackageCheck } from "lucide-react"

export default function EditProductPage() {
  const params = useParams()
  const id = params.id as string
  const { currentOrganization } = useOrganizationStore()

  const { data: product, isLoading, refetch } = useProduct(id)
  const { data: categoriesData } = useCategories(
    currentOrganization?.id || "",
    1,
    100
  )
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

  if (!product) {
    return <EnterpriseErrorState title="Product not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Edit Product"
        description={`Update identity, classification, compliance, and inventory policy for ${product.name}.`}
        icon={PackageCheck}
      />

      <ProductForm
        initialData={product}
        categories={categories}
        isEditing
      />
    </EnterprisePage>
  )
}
