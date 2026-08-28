"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Edit, Trash2, MoreHorizontal, DollarSign } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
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
import { useProductPrices, useDeletePriceListEntry } from "@/features/catalog/hooks"
import { cn, formatCurrency } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"

interface PriceListEntryListProps {
  className?: string
  productId: string
}

export function PriceListEntryList({ className, productId }: PriceListEntryListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const deleteMutation = useDeletePriceListEntry()

  const { data: prices, isLoading, isError } = useProductPrices(
    productId,
    currentOrganization?.id || "",
    undefined
  )

  const handleDelete = () => {
    if (deleteId) {
      deleteMutation.mutate(deleteId, {
        onSuccess: () => setDeleteId(null),
      })
    }
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load prices. Please try again.
      </div>
    )
  }

  if (!prices || prices.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
        <DollarSign className="h-8 w-8 text-muted-foreground/50" />
        <h4 className="mt-2 text-sm font-medium">No prices found</h4>
        <p className="text-xs text-muted-foreground">
          This product has not been added to any price list
        </p>
      </div>
    )
  }

  return (
    <div className={cn("space-y-3", className)}>
      {prices.map((price) => (
        <Card key={price.price_list_id}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                  <DollarSign className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="font-medium">{price.price_list_name}</p>
                  <div className="flex items-center gap-3 text-sm">
                    <span className="font-medium text-primary">
                      {formatCurrency(price.price, price.currency)}
                    </span>
                    {price.compare_at_price && (
                      <span className="text-muted-foreground line-through">
                        {formatCurrency(price.compare_at_price, price.currency)}
                      </span>
                    )}
                    <Badge variant="outline" className="text-xs">
                      {price.tax_inclusive ? "Tax Inclusive" : "Tax Exclusive"}
                    </Badge>
                    {price.min_quantity > 1 && (
                      <span className="text-xs text-muted-foreground">
                        Min Qty: {price.min_quantity}
                      </span>
                    )}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant="success">Active</Badge>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="ghost" size="icon">
                      <MoreHorizontal className="h-4 w-4" />
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end">
                    <DropdownMenuItem
                      onClick={() =>
                        router.push(`/catalog/price-lists/${price.price_list_id}/entries/${price.product_id}/edit`)
                      }
                    >
                      <Edit className="mr-2 h-4 w-4" />
                      Edit
                    </DropdownMenuItem>
                    <DropdownMenuItem
                      className="text-destructive"
                      onClick={() => setDeleteId(price.price_list_id)}
                    >
                      <Trash2 className="mr-2 h-4 w-4" />
                      Remove
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove from Price List</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will remove the product from the price list.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Removing..." : "Remove"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}