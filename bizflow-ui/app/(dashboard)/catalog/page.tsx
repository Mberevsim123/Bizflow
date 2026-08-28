"use client"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Package, Layers, DollarSign, Tags } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { CATALOG_ROUTES } from "@/features/catalog/constants"

export default function CatalogPage() {
  const stats = [
    {
      title: "Total Products",
      value: "0",
      icon: Package,
      href: CATALOG_ROUTES.PRODUCTS,
    },
    {
      title: "Categories",
      value: "0",
      icon: Layers,
      href: CATALOG_ROUTES.CATEGORIES,
    },
    {
      title: "Price Lists",
      value: "0",
      icon: DollarSign,
      href: CATALOG_ROUTES.PRICE_LISTS,
    },
    {
      title: "Variants",
      value: "0",
      icon: Tags,
      href: CATALOG_ROUTES.PRODUCTS,
    },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Catalog</h1>
        <p className="text-muted-foreground">
          Manage your products, categories, and pricing.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <Card key={stat.title}>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {stat.title}
                </CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{stat.value}</div>
                <Button variant="ghost" size="sm" className="mt-2 px-0" asChild>
                  <Link href={stat.href}>View Details →</Link>
                </Button>
              </CardContent>
            </Card>
          )
        })}
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Categories</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Organize your products with categories and subcategories.
            </p>
            <Button className="mt-4" asChild>
              <Link href={CATALOG_ROUTES.CATEGORIES}>Manage Categories</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Products</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Create and manage your product catalog.
            </p>
            <Button className="mt-4" asChild>
              <Link href={CATALOG_ROUTES.PRODUCTS}>Manage Products</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Price Lists</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Configure pricing for your products.
            </p>
            <Button className="mt-4" variant="outline" asChild>
              <Link href={CATALOG_ROUTES.PRICE_LISTS}>Manage Price Lists</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}