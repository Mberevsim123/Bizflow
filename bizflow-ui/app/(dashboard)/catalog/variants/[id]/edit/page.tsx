"use client"

import { useParams, useSearchParams, useRouter } from "next/navigation"
import { VariantForm } from "@/components/catalog/variant-form"
import { useProduct, useUpdateVariant } from "@/features/catalog/hooks"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditVariantPage() {
  const params = useParams()
  const searchParams = useSearchParams()
  const router = useRouter()
  const id = params.id as string
  const productId = searchParams.get("product")

  const { data: product, isLoading } = useProduct(productId || "")
  const updateVariant = useUpdateVariant()

  const variant = product?.variants?.find((v) => v.id === id)

  const handleSuccess = () => {
    router.push(`/catalog/products/${productId}`)
  }

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-2xl">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      </div>
    )
  }

  if (!variant) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Variant not found.
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Variant</h1>
        <p className="text-muted-foreground">
          Update variant details for {variant.name}.
        </p>
      </div>

      <VariantForm
        productId={productId || ""}
        initialData={variant}
        isEditing
        onSuccess={handleSuccess}
      />
    </div>
  )
}