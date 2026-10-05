"use client"

import { useParams } from "next/navigation"
import { PriceListForm } from "@/components/catalog/price-list-form"
import { EnterpriseErrorState, EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { usePriceList } from "@/features/catalog/hooks"
import { Skeleton } from "@/components/ui/skeleton"
import { BadgeDollarSign } from "lucide-react"

export default function EditPriceListPage() {
  const params = useParams()
  const id = params.id as string

  const { data: priceList, isLoading, refetch } = usePriceList(id)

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

  if (!priceList) {
    return <EnterpriseErrorState title="Price list not found" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Edit Price List"
        description={`Update currency, tax behavior, validity, and activation policy for ${priceList.name}.`}
        icon={BadgeDollarSign}
      />

      <PriceListForm initialData={priceList} isEditing />
    </EnterprisePage>
  )
}
