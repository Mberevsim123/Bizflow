"use client"

import { Button } from "@/components/ui/button"
import { Package, Plus } from "lucide-react"
import Link from "next/link"
import { ProductList } from "@/components/catalog/product-list"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function ProductsPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Products"
        description="Search, filter, review, and act on product records across the catalog."
        icon={Package}
        actions={
          <Button asChild>
            <Link href={CATALOG_ROUTES.PRODUCT_CREATE}>
              <Plus className="mr-2 h-4 w-4" />
              Create Product
            </Link>
          </Button>
        }
      />

      <EnterpriseSection>
        <ProductList organizationId={currentOrganization?.id || ""} />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
