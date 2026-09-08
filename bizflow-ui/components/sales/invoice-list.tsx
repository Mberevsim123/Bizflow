"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { DollarSign, Search, Eye, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useInvoices } from "@/features/sales/hooks"
import { INVOICE_STATUS_COLORS, INVOICE_STATUS_OPTIONS, SALES_ROUTES } from "@/features/sales/constants"
import { cn, formatDate, formatCurrency, useDebounce } from "@/lib"
import { InvoiceStatus } from "@/features/sales/types"

interface InvoiceListProps {
  className?: string
  orderId?: string
}

export function InvoiceList({ className, orderId }: InvoiceListProps) {
  const router = useRouter()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<InvoiceStatus | "">("")
  const [search, setSearch] = useState("")
  const debouncedSearch = useDebounce(search, 300)
  const pageSize = 20

  const { data, isLoading, isError } = useInvoices({
    page,
    limit: pageSize,
    offset: (page - 1) * pageSize,
    status: status || undefined,
    search: debouncedSearch || undefined,
    order_id: orderId,
  })

  const invoices = data?.items || []
  const totalPages = data?.pages || 1

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <div className="flex gap-4">
          <Skeleton className="h-10 flex-1" />
          <Skeleton className="h-10 w-40" />
        </div>
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    )
  }

  if (isError) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load invoices. Please try again.
      </div>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search invoices..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
          <Select value={status} onValueChange={(value) => setStatus(value as InvoiceStatus | "")}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">All Status</SelectItem>
            {INVOICE_STATUS_OPTIONS.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {invoices.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-lg border border-dashed p-8 text-center">
          <DollarSign className="h-8 w-8 text-muted-foreground/50" />
          <h4 className="mt-2 text-sm font-medium">No invoices</h4>
          <p className="text-xs text-muted-foreground">
            {search || status ? "Try adjusting your filters" : "No invoices found"}
          </p>
        </div>
      ) : (
        <>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Invoice #</TableHead>
                  <TableHead>Customer</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Balance</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {invoices.map((invoice) => {
                  const statusColor = INVOICE_STATUS_COLORS[invoice.status] || "bg-gray-100 text-gray-700"

                  return (
                    <TableRow
                      key={invoice.id}
                      className="cursor-pointer hover:bg-muted/50"
                      onClick={() => router.push(SALES_ROUTES.INVOICE_DETAIL(invoice.id))}
                    >
                      <TableCell className="font-medium">{invoice.invoice_number}</TableCell>
                      <TableCell>{invoice.customer_name || invoice.customer_id.slice(0, 8)}</TableCell>
                      <TableCell>{formatDate(invoice.invoice_date)}</TableCell>
                      <TableCell className="font-medium">{formatCurrency(invoice.total)}</TableCell>
                      <TableCell className={invoice.balance_due > 0 ? "text-destructive" : "text-green-600"}>
                        {formatCurrency(invoice.balance_due)}
                      </TableCell>
                      <TableCell>
                        <Badge className={cn("text-xs", statusColor)}>
                          {invoice.status.replace("_", " ")}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => router.push(SALES_ROUTES.INVOICE_DETAIL(invoice.id))}>
                              <Eye className="mr-2 h-4 w-4" />
                              View
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </div>

          {totalPages > 1 && (
            <div className="flex justify-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page - 1)}
                disabled={page <= 1}
              >
                Previous
              </Button>
              <span className="flex items-center text-sm text-muted-foreground">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(page + 1)}
                disabled={page >= totalPages}
              >
                Next
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  )
}