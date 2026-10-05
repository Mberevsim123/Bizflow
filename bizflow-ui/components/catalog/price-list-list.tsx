"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { DollarSign, Edit, Eye, MoreHorizontal, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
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
import { usePriceLists, useDeletePriceList } from "@/features/catalog/hooks"
import { CATALOG_ROUTES } from "@/features/catalog/constants"
import { cn } from "@/lib/utils"

interface PriceListListProps {
  organizationId: string
  className?: string
}

export function PriceListList({ organizationId, className }: PriceListListProps) {
  const router = useRouter()
  const [page, setPage] = useState(1)
  const [deleteId, setDeleteId] = useState<string | null>(null)
  const pageSize = 10
  const includeInactive = true

  const { data, isLoading, isError, refetch } = usePriceLists(organizationId, page, pageSize, includeInactive)
  const deleteMutation = useDeletePriceList()

  const priceLists = data?.items || []
  const totalPages = data?.pages || 1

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
        <Skeleton className="h-80 w-full" />
      </div>
    )
  }

  if (isError) {
    return <EnterpriseErrorState title="Failed to load price lists" onRetry={() => refetch()} />
  }

  if (priceLists.length === 0) {
    return (
      <EnterpriseEmptyState
        icon={DollarSign}
        title="No price lists"
        description="Create the first price list for this catalog."
        action={
          <Button asChild>
            <Link href={CATALOG_ROUTES.PRICE_LIST_CREATE}>Create Price List</Link>
          </Button>
        }
      />
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <EnterpriseTableSurface>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Price List</TableHead>
              <TableHead>Currency</TableHead>
              <TableHead>Tax</TableHead>
              <TableHead>Default</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {priceLists.map((priceList) => (
              <TableRow
                key={priceList.id}
                className="cursor-pointer"
                onClick={() => router.push(CATALOG_ROUTES.PRICE_LIST_DETAIL(priceList.id))}
              >
                <TableCell>
                  <div className="min-w-0">
                    <p className="font-medium text-foreground">{priceList.name}</p>
                    <p className="truncate text-xs text-muted-foreground">{priceList.description || priceList.slug}</p>
                  </div>
                </TableCell>
                <TableCell className="font-medium">{priceList.currency}</TableCell>
                <TableCell className="text-muted-foreground">
                  {priceList.tax_inclusive ? "Tax Inclusive" : "Tax Exclusive"}
                </TableCell>
                <TableCell>
                  {priceList.is_default ? (
                    <EnterpriseStatusBadge status="confirmed" label="Default" />
                  ) : (
                    <span className="text-sm text-muted-foreground">No</span>
                  )}
                </TableCell>
                <TableCell>
                  <EnterpriseStatusBadge status={priceList.is_active ? "active" : "inactive"} label={priceList.is_active ? "Active" : "Inactive"} />
                </TableCell>
                <TableCell className="text-right" onClick={(event) => event.stopPropagation()}>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" aria-label={`Actions for ${priceList.name}`}>
                        <MoreHorizontal className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => router.push(CATALOG_ROUTES.PRICE_LIST_DETAIL(priceList.id))}>
                        <Eye className="mr-2 h-4 w-4" />
                        View Details
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => router.push(CATALOG_ROUTES.PRICE_LIST_EDIT(priceList.id))}>
                        <Edit className="mr-2 h-4 w-4" />
                        Edit
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        className="text-destructive"
                        onClick={() => setDeleteId(priceList.id)}
                        disabled={priceList.is_default}
                      >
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

      {totalPages > 1 && (
        <div className="flex items-center justify-between gap-2 border-t pt-3">
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(page - 1)}
            disabled={page <= 1}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(page + 1)}
            disabled={page >= totalPages}
          >
            Next
          </Button>
          </div>
        </div>
      )}

      <AlertDialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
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
