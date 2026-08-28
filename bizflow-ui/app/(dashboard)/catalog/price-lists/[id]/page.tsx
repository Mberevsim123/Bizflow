"use client"

import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { DollarSign, Edit, Trash2, ArrowLeft, Calendar, Currency, Tag } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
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
import { usePriceList, useDeletePriceList } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { formatDate, formatCurrency } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"
import { useState } from "react"

export default function PriceListDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params.id as string
  const { currentOrganization } = useOrganizationStore()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: priceList, isLoading, isError } = usePriceList(id)
  const deleteMutation = useDeletePriceList()

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CATALOG_ROUTES.PRICE_LISTS)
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
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
      </div>
    )
  }

  if (isError || !priceList) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load price list details. Please try again.
      </div>
    )
  }

  const stats = [
    { label: "Currency", value: priceList.currency, icon: Currency },
    { label: "Status", value: priceList.is_active ? "Active" : "Inactive", icon: Tag },
    { label: "Default", value: priceList.is_default ? "Yes" : "No", icon: DollarSign },
    { label: "Entries", value: priceList.entries?.length || 0, icon: Tag },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => router.push(CATALOG_ROUTES.PRICE_LISTS)}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight">{priceList.name}</h1>
              <Badge variant={priceList.is_active ? "success" : "secondary"}>
                {priceList.is_active ? "Active" : "Inactive"}
              </Badge>
            </div>
            <p className="text-muted-foreground">
              Created {formatDate(priceList.created_at)} • Slug: {priceList.slug}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" asChild>
            <Link href={`${CATALOG_ROUTES.PRICE_LIST_DETAIL(priceList.id)}/edit`}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
            </Link>
          </Button>
          {!priceList.is_default && (
            <Button
              variant="destructive"
              onClick={() => setShowDeleteDialog(true)}
            >
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          )}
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

      {/* Details */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {priceList.description && (
              <div>
                <p className="text-sm font-medium text-muted-foreground">Description</p>
                <p className="text-sm">{priceList.description}</p>
              </div>
            )}
            <div>
              <p className="text-sm font-medium text-muted-foreground">Tax Inclusive</p>
              <p className="text-sm">{priceList.tax_inclusive ? "Yes" : "No"}</p>
            </div>
            {priceList.valid_from && (
              <div>
                <p className="text-sm font-medium text-muted-foreground">Valid From</p>
                <p className="text-sm">{formatDate(priceList.valid_from)}</p>
              </div>
            )}
            {priceList.valid_to && (
              <div>
                <p className="text-sm font-medium text-muted-foreground">Valid To</p>
                <p className="text-sm">{formatDate(priceList.valid_to)}</p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Entries</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {priceList.entries?.length === 0 ? (
                <p className="text-sm text-muted-foreground">No entries yet</p>
              ) : (
                priceList.entries?.slice(0, 5).map((entry) => (
                  <div
                    key={entry.id}
                    className="flex items-center justify-between rounded-lg border p-3"
                  >
                    <div>
                      <p className="text-sm font-medium">Product ID: {entry.product_id.slice(0, 8)}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatCurrency(entry.price, priceList.currency)}
                      </p>
                    </div>
                    <Badge variant="outline" className="text-xs">
                      Min: {entry.min_quantity}
                    </Badge>
                  </div>
                ))
              )}
              {priceList.entries && priceList.entries.length > 5 && (
                <p className="text-xs text-muted-foreground">
                  +{priceList.entries.length - 5} more entries
                </p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Price List</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the price list
              and all its entries.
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