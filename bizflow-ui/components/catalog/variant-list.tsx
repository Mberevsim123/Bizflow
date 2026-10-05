"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { Edit, Trash2, MoreHorizontal, Package } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import {
  EnterpriseEmptyState,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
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
import type { ProductVariant } from "@/features/catalog/types"
import { useDeleteVariant } from "@/features/catalog/hooks"
import { cn } from "@/lib/utils"
import { formatCurrency } from "@/lib/utils"
import { CATALOG_ROUTES } from "@/features/catalog/constants"

interface VariantListProps {
  className?: string
  productId: string
  variants: ProductVariant[]
}

export function VariantList({ className, productId, variants }: VariantListProps) {
  const router = useRouter()
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const deleteMutation = useDeleteVariant(productId)

  const handleDelete = () => {
    if (deleteId) {
      deleteMutation.mutate(deleteId, {
        onSuccess: () => setDeleteId(null),
      })
    }
  }

  if (variants.length === 0) {
    return (
      <EnterpriseEmptyState
        icon={Package}
        title="No variants"
        description="Add variants to this product for sizes, colors, or configurations."
      />
    )
  }

  return (
    <div className={cn("space-y-3", className)}>
      <EnterpriseTableSurface>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Variant</TableHead>
              <TableHead>SKU</TableHead>
              <TableHead>Attributes</TableHead>
              <TableHead>Price Adjustment</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {variants.map((variant) => (
              <TableRow key={variant.id}>
                <TableCell className="font-medium">{variant.name}</TableCell>
                <TableCell className="font-mono text-xs">{variant.sku}</TableCell>
                <TableCell>
                  {variant.attributes && Object.keys(variant.attributes).length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {Object.entries(variant.attributes).map(([key, value]) => (
                        <Badge key={key} variant="outline" className="font-normal">
                          {key}: {value}
                        </Badge>
                      ))}
                    </div>
                  ) : (
                    <span className="text-muted-foreground">Not set</span>
                  )}
                </TableCell>
                <TableCell>
                  {variant.price_adjustment !== null && variant.price_adjustment !== undefined
                    ? `${variant.price_adjustment > 0 ? "+" : ""}${formatCurrency(variant.price_adjustment)}`
                    : "—"}
                </TableCell>
                <TableCell>
                  <EnterpriseStatusBadge status={variant.is_active ? "active" : "inactive"} label={variant.is_active ? "Active" : "Inactive"} />
                </TableCell>
                <TableCell className="text-right">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" aria-label={`Actions for ${variant.name}`}>
                        <MoreHorizontal className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => router.push(CATALOG_ROUTES.VARIANT_EDIT(variant.id, productId))}>
                        <Edit className="mr-2 h-4 w-4" />
                        Edit
                      </DropdownMenuItem>
                      <DropdownMenuItem className="text-destructive" onClick={() => setDeleteId(variant.id)}>
                        <Trash2 className="mr-2 h-4 w-4" />
                        Delete
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </EnterpriseTableSurface>

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Variant</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the variant.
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
