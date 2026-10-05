"use client"

import { Button } from "@/components/ui/button"
import { FolderTree, Plus } from "lucide-react"
import Link from "next/link"
import { CategoryTree } from "@/components/catalog/category-tree"
import { EnterprisePage, EnterprisePageHeader, EnterpriseSection } from "@/components/shared/enterprise-ui"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function CategoriesPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Categories"
        description="Organize product taxonomy, merchandising groups, and nested catalog structure."
        icon={FolderTree}
        actions={
          <Button asChild>
            <Link href={CATALOG_ROUTES.CATEGORY_CREATE}>
              <Plus className="mr-2 h-4 w-4" />
              Create Category
            </Link>
          </Button>
        }
      />

      <EnterpriseSection>
        <CategoryTree organizationId={currentOrganization?.id || ""} />
      </EnterpriseSection>
    </EnterprisePage>
  )
}
