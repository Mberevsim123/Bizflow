"use client"

import { PriceListForm } from "@/components/catalog/price-list-form"
import { EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { BadgeDollarSign } from "lucide-react"

export default function CreatePriceListPage() {
  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Create Price List"
        description="Define a commercial price list with currency, tax behavior, validity, and activation policy."
        icon={BadgeDollarSign}
      />

      <PriceListForm />
    </EnterprisePage>
  )
}
