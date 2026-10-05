"use client"

import { FulfillmentList } from "@/components/sales/fulfillment-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { Package } from "lucide-react"

export default function FulfillmentsPage() {
  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales"
        title="Fulfillments"
        description="Manage shipments and delivery status."
        icon={Package}
      />

      <EnterpriseSection>
        <FulfillmentList />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
