"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Calendar, CheckCircle, DollarSign, FileText, Package, Trash2 } from "lucide-react"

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
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  EnterpriseErrorState,
  EnterpriseMetric,
  EnterprisePage,
  EnterprisePageHeader,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
} from "@/components/shared/enterprise-ui"
import { SALES_ROUTES } from "@/features/sales/constants"
import { useConvertQuotation, useDeleteQuotation, useQuotation } from "@/features/sales/hooks"
import { SalesQuotationStatus } from "@/features/sales/types"
import { formatCurrency, formatDate } from "@/lib"

interface QuotationDetailProps {
  id: string
}

export function QuotationDetail({ id }: QuotationDetailProps) {
  const router = useRouter()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: quotation, isLoading, isError, refetch } = useQuotation(id)
  const convertMutation = useConvertQuotation()
  const deleteMutation = useDeleteQuotation()

  const canConvert =
    quotation?.status === SalesQuotationStatus.SENT ||
    quotation?.status === SalesQuotationStatus.APPROVED

  const handleConvert = () => {
    convertMutation.mutate(
      { quotationId: id, data: {} },
      {
        onSuccess: (result) => router.push(SALES_ROUTES.ORDER_DETAIL(result.order.id)),
      }
    )
  }

  const handleDelete = () => {
    deleteMutation.mutate(id, {
      onSuccess: () => router.push(SALES_ROUTES.QUOTATIONS),
    })
  }

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-72 w-full" />
      </EnterprisePage>
    )
  }

  if (isError || !quotation) {
    return <EnterpriseErrorState title="Failed to load quotation details" onRetry={() => refetch()} />
  }

  return (
    <EnterprisePage>
      <EnterprisePageHeader
        eyebrow="Sales Quotation"
        title={quotation.quotation_number}
        description={`Created ${formatDate(quotation.created_at)} · ${quotation.customer_name || quotation.customer_id.slice(0, 8)}`}
        icon={FileText}
        actions={
          <>
            {canConvert && (
              <Button onClick={handleConvert} disabled={convertMutation.isPending}>
                <CheckCircle className="mr-2 h-4 w-4" />
                Convert to Order
              </Button>
            )}
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)}>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          </>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <EnterpriseStatusBadge status={quotation.status} />
        <Button variant="ghost" className="w-fit px-0" onClick={() => router.push(SALES_ROUTES.QUOTATIONS)}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Quotations
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <EnterpriseMetric label="Total" value={formatCurrency(quotation.total)} icon={DollarSign} />
        <EnterpriseMetric label="Items" value={quotation.items?.length || 0} icon={Package} />
        <EnterpriseMetric label="Valid Until" value={quotation.valid_until ? formatDate(quotation.valid_until) : "N/A"} icon={Calendar} />
      </div>

      <EnterpriseTableSurface>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Product</TableHead>
              <TableHead>Quantity</TableHead>
              <TableHead>Unit Price</TableHead>
              <TableHead>Total</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {quotation.items?.map((item) => (
              <TableRow key={item.id}>
                <TableCell>
                  <div>
                    <p className="font-medium">{item.product_name || item.product_id.slice(0, 8)}</p>
                    {item.variant_name && <p className="text-xs text-muted-foreground">{item.variant_name}</p>}
                  </div>
                </TableCell>
                <TableCell>{item.quantity}</TableCell>
                <TableCell>{formatCurrency(item.unit_price)}</TableCell>
                <TableCell className="font-medium">{formatCurrency(item.total)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </EnterpriseTableSurface>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Quotation</AlertDialogTitle>
            <AlertDialogDescription>
              This action cannot be undone. This will permanently delete the quotation.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteMutation.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </EnterprisePage>
  )
}
