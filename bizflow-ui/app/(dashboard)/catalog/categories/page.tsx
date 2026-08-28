"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { CategoryTree } from "@/components/catalog/category-tree"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function CategoriesPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Categories</h1>
          <p className="text-muted-foreground">
            Organize your products with categories and subcategories.
          </p>
        </div>
        <Button asChild>
          <Link href={CATALOG_ROUTES.CATEGORY_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Category
          </Link>
        </Button>
      </div>

      <CategoryTree organizationId={currentOrganization?.id || ""} />
    </div>
  )
}