"use client"

import Link from "next/link"
import Image from "next/image"
import type { Route } from "next"
import { Building2, Search } from "lucide-react"
import { useState } from "react"
import { useMarketplaceBusinesses } from "@/features/marketplace"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"

export default function BusinessesPage() {
  const [search, setSearch] = useState("")
  const businesses = useMarketplaceBusinesses({ search, pageSize: 30 })

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Businesses</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Active businesses</h1>
          <p className="mt-2 text-sm text-muted-foreground">Browse businesses with active customer-facing catalogs.</p>
        </div>
        <Button asChild variant="outline" className="w-full md:w-auto">
          <Link href={"/organization" as Route}>My Businesses</Link>
        </Button>
      </div>

      <div className="relative max-w-xl">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
        <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search businesses" className="pl-9" />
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
    </div>
  )
}
