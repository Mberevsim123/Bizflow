"use client"

import Link from "next/link"
import Image from "next/image"
import type { Route } from "next"
import { useSearchParams } from "next/navigation"
import { PackageSearch, Search, ShoppingCart } from "lucide-react"
import { useState } from "react"
import { useMarketplaceProducts, type MarketplaceVariant } from "@/features/marketplace"
import { useCustomerCartStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { toast } from "@/hooks/use-toast"

function money(value: string | number | null, currency = "USD") {
  if (value === null) return "Price pending"
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(value))
}

export default function ProductsPage() {
  const searchParams = useSearchParams()
  const organizationId = searchParams.get("organizationId") || undefined
  const highlightedProductId = searchParams.get("productId")
  const [search, setSearch] = useState("")
  const [selectedVariants, setSelectedVariants] = useState<Record<string, string>>({})
  const products = useMarketplaceProducts({ search, organizationId, pageSize: 40 })
  const addItem = useCustomerCartStore((state) => state.addItem)
  const itemCount = useCustomerCartStore((state) => state.itemCount())

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">Products</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Customer catalog</h1>
          <p className="mt-2 text-sm text-muted-foreground">Active products with marketplace pricing are available for checkout.</p>
        </div>
        <Button asChild variant="outline" className="w-full gap-2 md:w-auto">
          <Link href={"/cart" as Route}>
            <ShoppingCart className="h-4 w-4" />
            Cart {itemCount ? `(${itemCount})` : ""}
          </Link>
        </Button>
      </div>

      <div className="relative max-w-xl">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
        <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search products" className="pl-9" />
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {(products.data?.items || []).map((product) => {
          const selectedVariantId = selectedVariants[product.id] || (product.price !== null ? "base" : product.variants[0]?.id)
          const selectedVariant: MarketplaceVariant | null =
            selectedVariantId && selectedVariantId !== "base"
              ? product.variants.find((variant) => variant.id === selectedVariantId) || null
              : null
          const selectedPrice = selectedVariant?.price ?? product.price
          const isInStock = selectedVariant?.in_stock ?? product.in_stock
          const availableQuantity = selectedVariant?.available_quantity ?? product.available_quantity
          const canBuy = selectedPrice !== null && isInStock
          return (
            <Card key={product.id} className={highlightedProductId === product.id ? "border-primary" : undefined}>
              <CardHeader className="space-y-3">
                <div className="aspect-[4/3] overflow-hidden rounded-md bg-muted">
                  {product.primary_image_url ? (
                    <Image src={product.primary_image_url} alt="" width={360} height={270} className="h-full w-full object-cover" unoptimized />
                  ) : (
                    <div className="flex h-full items-center justify-center">
                      <PackageSearch className="h-8 w-8 text-muted-foreground" />
                    </div>
                  )}
                </div>
                <div className="min-w-0">
                  <CardTitle className="truncate text-base">{product.name}</CardTitle>
                  <p className="mt-1 truncate text-sm text-muted-foreground">{product.business_name}</p>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {product.brand ? <Badge variant="outline">{product.brand}</Badge> : null}
                  {product.category_name ? <Badge variant="secondary">{product.category_name}</Badge> : null}
                </div>
                <p className="line-clamp-2 min-h-10 text-sm text-muted-foreground">
                  {product.short_description || product.description || "No product description provided."}
                </p>
                <div>
                  <p className="text-lg font-semibold">{money(selectedPrice, selectedVariant?.currency || product.currency)}</p>
                  {availableQuantity !== null ? (
                    <p className="text-xs text-muted-foreground">
                      {availableQuantity > 0 ? `${availableQuantity} available` : "Out of stock"}
                    </p>
                  ) : (
                    <p className="text-xs text-muted-foreground">Inventory not tracked</p>
                  )}
                </div>
                {product.variants.length ? (
                  <Select
                    value={selectedVariantId || "base"}
                    onValueChange={(value) =>
                      setSelectedVariants((current) => ({ ...current, [product.id]: value }))
                    }
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select option" />
                    </SelectTrigger>
                    <SelectContent>
                      {product.price !== null ? <SelectItem value="base">Standard</SelectItem> : null}
                      {product.variants.map((variant) => (
                        <SelectItem key={variant.id} value={variant.id} disabled={!variant.in_stock || variant.price === null}>
                          {variant.name} · {money(variant.price, variant.currency)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                ) : null}
              </CardContent>
              <CardFooter>
                <Button
                  className="w-full gap-2"
                  disabled={!canBuy}
                  onClick={() => {
                    addItem(product, selectedVariant)
                    toast.success("Added to cart", product.name)
                  }}
                >
                  <ShoppingCart className="h-4 w-4" />
                  Add to Cart
                </Button>
              </CardFooter>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
