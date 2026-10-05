"use client"

import Link from "next/link"
import Image from "next/image"
import type { Route } from "next"
import { Building2, PackageSearch, Search } from "lucide-react"
import { useState } from "react"
import { useMarketplaceBusinesses, useMarketplaceProducts } from "@/features/marketplace"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"

function money(value: string | number | null, currency = "USD") {
  if (value === null) return "Price pending"
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value))
}

export default function MarketplacePage() {
  const [search, setSearch] = useState("")
  const businesses = useMarketplaceBusinesses({ search, pageSize: 12 })
  const products = useMarketplaceProducts({ search, pageSize: 8 })

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Marketplace</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Discover businesses and products</h1>
          <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
            Browse active BizFlow businesses and customer-visible products.
          </p>
        </div>
        <Button asChild className="w-full gap-2 md:w-auto">
          <Link href={"/products" as Route}>
            <PackageSearch className="h-4 w-4" />
            Browse Products
          </Link>
        </Button>
      </div>

      <div className="relative max-w-xl">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
        <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search businesses or products" className="pl-9" />
      </div>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Businesses</h2>
          <Button asChild variant="ghost" size="sm">
            <Link href={"/businesses" as Route}>View all</Link>
          </Button>
        </div>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {(businesses.data?.items || []).map((business) => (
            <Card key={business.id}>
              <CardHeader className="flex-row items-center gap-3 space-y-0">
                <div className="flex h-11 w-11 items-center justify-center overflow-hidden rounded-md bg-muted">
                  {business.logo_url ? <Image src={business.logo_url} alt="" width={44} height={44} className="h-full w-full object-cover" unoptimized /> : <Building2 className="h-5 w-5 text-muted-foreground" />}
                </div>
                <div className="min-w-0">
                  <CardTitle className="truncate text-base">{business.name}</CardTitle>
                  <CardDescription className="truncate">@{business.slug}</CardDescription>
                </div>
              </CardHeader>
              <CardContent>
                <p className="line-clamp-2 min-h-10 text-sm text-muted-foreground">{business.description || "No business description provided."}</p>
                <Button asChild variant="outline" className="mt-4 w-full">
                  <Link href={`/products?organizationId=${business.id}` as Route}>View Products</Link>
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Featured Products</h2>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {(products.data?.items || []).map((product) => (
            <Link key={product.id} href={`/products?productId=${product.id}` as Route} className="rounded-md border bg-card p-3 text-card-foreground transition-colors hover:border-primary/40">
              <div className="aspect-[4/3] overflow-hidden rounded-md bg-muted">
                {product.primary_image_url ? (
                  <Image src={product.primary_image_url} alt="" width={360} height={270} className="h-full w-full object-cover" unoptimized />
                ) : (
                  <div className="flex h-full items-center justify-center">
                    <PackageSearch className="h-8 w-8 text-muted-foreground" />
                  </div>
                )}
              </div>
              <p className="mt-3 truncate font-medium">{product.name}</p>
              <p className="truncate text-sm text-muted-foreground">{product.business_name}</p>
              <p className="mt-2 text-sm font-semibold">{money(product.price, product.currency)}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  )
}
