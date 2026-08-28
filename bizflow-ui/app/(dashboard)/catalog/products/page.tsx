"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { ProductList } from "@/components/catalog/product-list"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function ProductsPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Products</h1>
          <p className="text-muted-foreground">
            Manage your product catalog.
          </p>
        </div>
        <Button asChild>
          <Link href={CATALOG_ROUTES.PRODUCT_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Product
          </Link>
        </Button>
      </div>

      <ProductList organizationId={currentOrganization?.id || ""} />
    </div>
  )
}