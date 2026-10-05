"use client"

import { useParams, useRouter } from "next/navigation"
import { VariantForm } from "@/components/catalog/variant-form"
import { EnterpriseErrorState, EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { useProduct } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { Skeleton } from "@/components/ui/skeleton"
import { Boxes } from "lucide-react"

export default function CreateVariantPage() {
  const params = useParams()
  const router = useRouter()
  const productId = params.id as string
  const { data: product, isLoading, refetch } = useProduct(productId)

  const handleSuccess = () => {
    router.push(CATALOG_ROUTES.PRODUCT_DETAIL(productId))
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

  if (!product) {
    return <EnterpriseErrorState title="Product not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Create Variant"
        description={`Add a sellable option for ${product.name}.`}
        icon={Boxes}
      />

      <VariantForm productId={product.id} onSuccess={handleSuccess} />
    </EnterprisePage>
  )
}
