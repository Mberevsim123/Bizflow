"use client"

import { useState } from "react"
import Link from "next/link"
import { useParams, useRouter } from "next/navigation"
import {
  ArrowLeft,
  CalendarDays,
  CircleDollarSign,
  Edit,
  Plus,
  ReceiptText,
  Tag,
  Trash2,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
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
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { PriceListEntryForm } from "@/components/catalog/price-list-entry-form"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseSection,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import {
  useDeletePriceList,
  useDeletePriceListEntry,
  usePriceList,
  usePriceListEntries,
  useProducts,
} from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import type { DecimalValue, PriceListEntry } from "@/features/catalog/types"
import { formatDate } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"

function toFiniteNumber(value: DecimalValue | null | undefined): number | null {
  if (value === null || value === undefined || value === "") return null

  const amount = typeof value === "number" ? value : Number(value)
  return Number.isFinite(amount) ? amount : null
}

function currencyLocale(currency: string): string {
  return currency.toUpperCase() === "NGN" ? "en-NG" : "en-US"
}

function formatMoney(value: DecimalValue | null | undefined, currency: string): string {
  const amount = toFiniteNumber(value)
  if (amount === null) return "—"

  return new Intl.NumberFormat(currencyLocale(currency), {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount)
}

function formatNullableDate(value: string | null | undefined, fallback = "—"): string {
  return value ? formatDate(value) || fallback : fallback
}

function formatQuantityRange(entry: Pick<PriceListEntry, "min_quantity" | "max_quantity">): string {
  if (entry.max_quantity === null) return `${entry.min_quantity}+`
  if (entry.min_quantity === entry.max_quantity) return `${entry.min_quantity}`
  return `${entry.min_quantity}–${entry.max_quantity}`
}

function productName(entry: PriceListEntry): string {
  return entry.product_name || `Product ${entry.product_id.slice(0, 8)}`
}

function productSku(entry: PriceListEntry): string {
  return entry.product_sku || "SKU unavailable"
}

export default function PriceListDetailPage() {
  const params = useParams()
  const router = useRouter()
  const id = params.id as string
  const { currentOrganization } = useOrganizationStore()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [entryDialogOpen, setEntryDialogOpen] = useState(false)
  const [deleteEntryId, setDeleteEntryId] = useState<string | null>(null)

  const {
    data: priceList,
    isLoading,
    isError,
    refetch,
  } = usePriceList(id)
  const {
    data: entriesData,
    isLoading: isEntriesLoading,
    isError: isEntriesError,
    refetch: refetchEntries,
  } = usePriceListEntries(id)
  const { data: productsData } = useProducts(currentOrganization?.id || "", 1, 100, "active")
  const deleteMutation = useDeletePriceList()
  const deleteEntryMutation = useDeletePriceListEntry(id)
  const entries = entriesData?.items || priceList?.entries || []
  const products = productsData?.items || []

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        router.push(CATALOG_ROUTES.PRICE_LISTS)
      },
    })
  }

  const handleDeleteEntry = () => {
    if (deleteEntryId) {
      deleteEntryMutation.mutate(deleteEntryId, {
        onSuccess: () => setDeleteEntryId(null),
      })
    }
  }

  if (isLoading) {
    return (
      <EnterprisePage>
        <div className="flex items-start gap-4">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-4 w-80" />
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-56 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !priceList) {
    return <EnterpriseErrorState title="Failed to load price list details" onRetry={() => refetch()} />
  }

  const entryCount = entriesData?.total ?? priceList.entry_count ?? entries.length
  const summaryCards = [
    { label: "Currency", value: priceList.currency, icon: CircleDollarSign },
    { label: "Status", value: priceList.is_active ? "Active" : "Inactive", icon: Tag },
    { label: "Default", value: priceList.is_default ? "Yes" : "No", icon: ReceiptText },
    { label: "Price Entries", value: entryCount, icon: CalendarDays },
  ]

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Catalog Price List"
        title={priceList.name}
        description={`Created ${formatNullableDate(priceList.created_at)} · Slug: ${priceList.slug}`}
        icon={CircleDollarSign}
        actions={
          <>
            <Button variant="outline" asChild>
              <Link href={CATALOG_ROUTES.PRICE_LIST_EDIT(priceList.id)}>
                <Edit className="mr-2 h-4 w-4" />
                Edit Price List
              </Link>
            </Button>
          <Dialog open={entryDialogOpen} onOpenChange={setEntryDialogOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus className="mr-2 h-4 w-4" />
                Add Product Price
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-xl">
              <DialogHeader>
                <DialogTitle>Add Product Price</DialogTitle>
              </DialogHeader>
              <PriceListEntryForm
                priceListId={priceList.id}
                products={products}
                onSuccess={() => setEntryDialogOpen(false)}
              />
            </DialogContent>
          </Dialog>
          {!priceList.is_default && (
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)}>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          )}
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <EnterpriseStatusBadge status={priceList.is_active ? "active" : "inactive"} label={priceList.is_active ? "Active" : "Inactive"} />
          {priceList.is_default && <EnterpriseStatusBadge status="confirmed" label="Default" />}
        </div>
        <Button
          variant="ghost"
          className="w-fit px-0"
          onClick={() => router.push(CATALOG_ROUTES.PRICE_LISTS)}
        >
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Price Lists
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {summaryCards.map((stat) => (
          <EnterpriseMetric key={stat.label} label={stat.label} value={stat.value} icon={stat.icon} />
        ))}
      </div>

      <EnterpriseSection title="Details" icon={ReceiptText} className="border bg-background p-4">
        <dl className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <div className="sm:col-span-2 lg:col-span-3">
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Description</dt>
            <dd className="mt-1 text-sm">{priceList.description || "No description provided."}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Tax Inclusive</dt>
            <dd className="mt-1 text-sm">{priceList.tax_inclusive ? "Yes" : "No"}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Valid From</dt>
            <dd className="mt-1 text-sm">{formatNullableDate(priceList.valid_from, "Immediately")}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Valid To</dt>
            <dd className="mt-1 text-sm">{formatNullableDate(priceList.valid_to, "No expiration")}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Created At</dt>
            <dd className="mt-1 text-sm">{formatNullableDate(priceList.created_at)}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium uppercase tracking-normal text-muted-foreground">Updated At</dt>
            <dd className="mt-1 text-sm">{formatNullableDate(priceList.updated_at)}</dd>
          </div>
        </dl>
      </EnterpriseSection>

      <EnterpriseSection title="Price Entries" icon={Tag} className="border bg-background p-4">
          {isEntriesError ? (
            <EnterpriseErrorState title="Failed to load product prices" onRetry={() => refetchEntries()} />
          ) : isEntriesLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, index) => (
                <Skeleton key={index} className="h-14 w-full" />
              ))}
            </div>
          ) : entries.length === 0 ? (
            <EnterpriseEmptyState
              icon={Tag}
              title="No product prices"
              description="No product prices have been added to this price list yet."
            />
          ) : (
            <EnterpriseTableSurface className="overflow-x-auto">
              <Table className="min-w-[980px]">
                <TableHeader>
                  <TableRow>
                    <TableHead>Product</TableHead>
                    <TableHead>SKU</TableHead>
                    <TableHead>Variant</TableHead>
                    <TableHead className="text-right">Price</TableHead>
                    <TableHead className="text-right">Compare At</TableHead>
                    <TableHead className="text-right">Cost</TableHead>
                    <TableHead>Quantity Range</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="w-12" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {entries.map((entry) => (
                    <TableRow key={entry.id}>
                      <TableCell className="max-w-[260px]">
                        <span className="block truncate font-medium" title={productName(entry)}>
                          {productName(entry)}
                        </span>
                      </TableCell>
                      <TableCell>
                        <span className="block max-w-[190px] truncate font-mono text-xs" title={productSku(entry)}>
                          {productSku(entry)}
                        </span>
                      </TableCell>
                      <TableCell>{entry.variant_name || "Default product"}</TableCell>
                      <TableCell className="text-right font-medium">
                        {formatMoney(entry.price, priceList.currency)}
                      </TableCell>
                      <TableCell className="text-right">
                        {formatMoney(entry.compare_at_price, priceList.currency)}
                      </TableCell>
                      <TableCell className="text-right">
                        {formatMoney(entry.cost_price, priceList.currency)}
                      </TableCell>
                      <TableCell>{formatQuantityRange(entry)}</TableCell>
                      <TableCell>
                        <EnterpriseStatusBadge status={entry.is_active ? "active" : "inactive"} label={entry.is_active ? "Active" : "Inactive"} />
                      </TableCell>
                      <TableCell>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => setDeleteEntryId(entry.id)}
                          aria-label={`Remove ${productName(entry)} from price list`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </EnterpriseTableSurface>
          )}
      </EnterpriseSection>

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

      <AlertDialog open={!!deleteEntryId} onOpenChange={() => setDeleteEntryId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Product Price</AlertDialogTitle>
            <AlertDialogDescription>
              This removes the product from this price list.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteEntry}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteEntryMutation.isPending ? "Removing..." : "Remove"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </EnterprisePage>
  )
}
