"use client"

import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { Package, Edit, Trash2, ArrowLeft, Tag, Layers, DollarSign, Weight, Info } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useProduct, useDeleteProduct } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { PRODUCT_STATUS_COLORS } from "@/features/catalog/constants"
import { formatDate, formatCurrency, cn } from "@/lib/utils"
import { VariantList } from "@/components/catalog/variant-list"
import { PriceListEntryList } from "@/components/catalog/price-list-entry-list"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { useState } from "react"

export default function ProductDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params.id as string
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: product, isLoading, isError } = useProduct(id)
  const deleteMutation = useDeleteProduct()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CATALOG_ROUTES.PRODUCTS)
      },
    })
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <Skeleton className="h-8 w-48" />
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      </div>
    )
  }

  if (isError || !product) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load product details. Please try again.
      </div>
    )
  }

  const stats = [
    { label: "SKU", value: product.sku, icon: Tag },
    { label: "Status", value: product.status, icon: Info },
    { label: "Variants", value: product.variants?.length || 0, icon: Layers },
    { label: "Category", value: product.category?.name || "Uncategorized", icon: Package },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push(CATALOG_ROUTES.PRODUCTS)}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight">{product.name}</h1>
              <Badge className={cn("text-xs", PRODUCT_STATUS_COLORS[product.status])}>
                {product.status}
              </Badge>
            </div>
            <p className="text-muted-foreground">
              Created {formatDate(product.created_at)} • SKU: {product.sku}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" asChild>
            <Link href={`${CATALOG_ROUTES.PRODUCT_DETAIL(product.id)}/edit`}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
          <Button
            variant="destructive"
            onClick={() => setShowDeleteDialog(true)}
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <Card key={stat.label}>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {stat.label}
                </CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-sm font-medium">{stat.value}</div>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Product Details */}
      <Card>
        <CardHeader>
          <CardTitle>Product Information</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2">
            {product.description && (
              <div className="col-span-2">
                <p className="text-sm font-medium text-muted-foreground">Description</p>
                <p className="text-sm">{product.description}</p>
              </div>
            )}
            {product.short_description && (
              <div className="col-span-2">
                <p className="text-sm font-medium text-muted-foreground">Short Description</p>
                <p className="text-sm">{product.short_description}</p>
              </div>
            )}
            <div>
              <p className="text-sm font-medium text-muted-foreground">Unit</p>
              <p className="text-sm">{product.unit || "N/A"}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Barcode</p>
              <p className="text-sm">{product.barcode || "N/A"}</p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Weight</p>
              <p className="text-sm">
                {product.weight ? `${product.weight} ${product.weight_unit || ""}` : "N/A"}
              </p>
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Taxable</p>
              <p className="text-sm">{product.is_taxable ? "Yes" : "No"}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Tabs */}
      <Tabs defaultValue="variants">
        <TabsList>
          <TabsTrigger value="variants">Variants ({product.variants?.length || 0})</TabsTrigger>
          <TabsTrigger value="prices">Prices</TabsTrigger>
        </TabsList>
        <TabsContent value="variants" className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              Manage product variations
            </p>
            <Button asChild>
              <Link href={`${CATALOG_ROUTES.PRODUCT_DETAIL(product.id)}/variants/create`}>
                Add Variant
              </Link>
            </Button>
          </div>
          <VariantList productId={product.id} variants={product.variants || []} />
        </TabsContent>
        <TabsContent value="prices" className="space-y-4">
          <PriceListEntryList productId={product.id} />
        </TabsContent>
      </Tabs>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Product</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the product
              and all its variants.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}