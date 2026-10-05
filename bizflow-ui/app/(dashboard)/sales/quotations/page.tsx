"use client"

import { Button } from "@/components/ui/button"
import { FileText, Plus } from "lucide-react"
import Link from "next/link"
import { QuotationList } from "@/components/sales/quotation-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function QuotationsPage() {
  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Quotations"
        description="Manage customer quotations and conversion to orders."
        icon={FileText}
        actions={
          <Button asChild>
            <Link href={SALES_ROUTES.QUOTATION_CREATE}>
              <Plus className="mr-2 h-4 w-4" />
              New Quotation
            </Link>
          </Button>
        }
      />

      <EnterpriseSection>
        <QuotationList />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
