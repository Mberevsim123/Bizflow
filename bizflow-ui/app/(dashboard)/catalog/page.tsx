"use client"

import {
  CheckCircle2,
  DollarSign,
  Layers,
  Package,
  Plus,
} from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import {
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
} from "@/components/shared/enterprise-ui"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { useCategories, usePriceLists, useProducts } from "@/features/catalog/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"

export default function CatalogPage() {
  const { currentOrganization } = useOrganizationStore()
  const organizationId = currentOrganization?.id || ""
  const { data: productsData, isLoading: isProductsLoading } = useProducts(organizationId, 1, 1)
  const { data: activeProductsData, isLoading: isActiveProductsLoading } = useProducts(organizationId, 1, 1, "active")
  const { data: categoriesData, isLoading: isCategoriesLoading } = useCategories(organizationId, 1, 1, true)
  const { data: priceListsData, isLoading: isPriceListsLoading } = usePriceLists(organizationId, 1, 1, true)

  const stats = [
    {
      title: "Total Products",
      value: productsData?.total,
      loading: isProductsLoading,
      icon: Package,
      href: CATALOG_ROUTES.PRODUCTS,
    },
    {
      title: "Categories",
      value: categoriesData?.total,
      loading: isCategoriesLoading,
      icon: Layers,
      href: CATALOG_ROUTES.CATEGORIES,
    },
    {
      title: "Price Lists",
      value: priceListsData?.total,
      loading: isPriceListsLoading,
      icon: DollarSign,
      href: CATALOG_ROUTES.PRICE_LISTS,
    },
    {
      title: "Active Products",
      value: activeProductsData?.total,
      loading: isActiveProductsLoading,
      icon: CheckCircle2,
      href: CATALOG_ROUTES.PRODUCTS,
    },
  ]

  const operations = [
    {
      title: "Products",
      detail: "Items, variants, inventory policy",
      icon: Package,
      href: CATALOG_ROUTES.PRODUCTS,
      createHref: CATALOG_ROUTES.PRODUCT_CREATE,
      createLabel: "New Product",
    },
    {
      title: "Categories",
      detail: "Taxonomy and grouping",
      icon: Layers,
      href: CATALOG_ROUTES.CATEGORIES,
      createHref: CATALOG_ROUTES.CATEGORY_CREATE,
      createLabel: "New Category",
    },
    {
      title: "Price Lists",
      detail: "Pricing and currencies",
      icon: DollarSign,
      href: CATALOG_ROUTES.PRICE_LISTS,
      createHref: CATALOG_ROUTES.PRICE_LIST_CREATE,
      createLabel: "New Price List",
    },
  ]

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog"
        title="Catalog"
        description="Products, categories, and pricing."
        icon={Package}
        actions={
          <>
            <Button variant="outline" asChild>
              <Link href={CATALOG_ROUTES.PRODUCTS}>View Products</Link>
            </Button>
            <Button asChild>
              <Link href={CATALOG_ROUTES.PRODUCT_CREATE}>
                <Plus className="mr-2 h-4 w-4" />
                Create Product
              </Link>
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <EnterpriseMetric
            key={stat.title}
            label={stat.title}
            value={stat.loading ? <Skeleton className="h-8 w-16" /> : (stat.value ?? 0).toLocaleString()}
            icon={stat.icon}
            description={stat.title === "Active Products" ? "Ready to use" : undefined}
          />
        ))}
      </div>

      <EnterpriseSection
        title="Operations"
      >
        <div className="divide-y border bg-background">
          {operations.map((operation) => {
            const Icon = operation.icon
            return (
              <div
                key={operation.title}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <Link href={operation.href} className="flex min-w-0 flex-1 gap-3 transition-colors hover:text-primary">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-muted/30">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </span>
                  <span className="min-w-0 self-center">
                    <span className="block text-sm font-semibold text-foreground">{operation.title}</span>
                    <span className="mt-1 block text-sm text-muted-foreground">{operation.detail}</span>
                  </span>
                </Link>
                <div className="flex gap-2 sm:justify-end">
                  <Button variant="outline" size="sm" asChild>
                    <Link href={operation.href}>Open</Link>
                  </Button>
                  <Button size="sm" asChild>
                    <Link href={operation.createHref}>{operation.createLabel}</Link>
                  </Button>
                </div>
              </div>
            )
          })}
        </div>
      </EnterpriseSection>
    </EnterprisePage>
  )
}
