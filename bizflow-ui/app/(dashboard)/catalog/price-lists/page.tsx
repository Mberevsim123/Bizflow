"use client"

import { Button } from "@/components/ui/button"
import { CircleDollarSign, Plus } from "lucide-react"
import Link from "next/link"
import { PriceListList } from "@/components/catalog/price-list-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function PriceListsPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Price Lists"
        description="Manage currencies, pricing strategy, tax treatment, and product price entries."
        icon={CircleDollarSign}
        actions={
          <Button asChild>
            <Link href={CATALOG_ROUTES.PRICE_LIST_CREATE}>
              <Plus className="mr-2 h-4 w-4" />
              Create Price List
            </Link>
          </Button>
        }
      />

      <EnterpriseSection>
        <PriceListList organizationId={currentOrganization?.id || ""} />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
