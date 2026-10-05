"use client"

import { QuotationForm } from "@/components/sales/quotation-form"
import { EnterprisePage, EnterprisePageHeader } from "@/components/shared/enterprise-ui"
import { FileText } from "lucide-react"

export default function CreateQuotationPage() {
  return (
    <EnterprisePage className="max-w-5xl">
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Create Quotation"
        description="Prepare a customer quotation with items, pricing, terms, and validity."
        icon={FileText}
      />

      <QuotationForm />
    </EnterprisePage>
  )
}
