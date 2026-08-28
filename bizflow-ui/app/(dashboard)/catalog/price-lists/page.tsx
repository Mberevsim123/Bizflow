"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { PriceListList } from "@/components/catalog/price-list-list"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useOrganizationStore } from "@/stores"

export default function PriceListsPage() {
  const { currentOrganization } = useOrganizationStore()

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Price Lists</h1>
          <p className="text-muted-foreground">
            Manage your pricing strategies.
          </p>
        </div>
        <Button asChild>
          <Link href={CATALOG_ROUTES.PRICE_LIST_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Price List
          </Link>
        </Button>
      </div>

      <PriceListList organizationId={currentOrganization?.id || ""} />
    </div>
  )
}