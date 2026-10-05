"use client"

import { InvoiceList } from "@/components/sales/invoice-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { DollarSign } from "lucide-react"

export default function InvoicesPage() {
  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Invoices"
        description="Manage invoices and payment status."
        icon={DollarSign}
      />

      <EnterpriseSection>
        <InvoiceList />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
