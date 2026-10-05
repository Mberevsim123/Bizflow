"use client"

import { useParams, useSearchParams, useRouter } from "next/navigation"
import { VariantForm } from "@/components/catalog/variant-form"
import { EnterpriseErrorState, EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useProduct } from "@/features/catalog/hooks"
import { Skeleton } from "@/components/ui/skeleton"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { Boxes } from "lucide-react"

export default function EditVariantPage() {
  const params = useParams()
  const searchParams = useSearchParams()
  const router = useRouter()
  const id = params.id as string
  const productId = searchParams.get("product")

  const { data: product, isLoading, refetch } = useProduct(productId || "")

  const variant = product?.variants?.find((v) => v.id === id)

  const handleSuccess = () => {
    if (productId) {
      router.push(CATALOG_ROUTES.PRODUCT_DETAIL(productId))
    }
  }

  if (isLoading) {
    return (
      <EnterprisePage className="max-w-5xl">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      </EnterprisePage>
    )
  }

  if (!variant) {
    return <EnterpriseErrorState title="Variant not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Edit Variant"
        description={`Update identity, attributes, commercial profile, and availability for ${variant.name}.`}
        icon={Boxes}
      />

      <VariantForm
        productId={productId || ""}
        initialData={variant}
        isEditing
        onSuccess={handleSuccess}
      />
    </EnterprisePage>
  )
}
