"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { FileText, Search, Eye, MoreHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import {
  EnterpriseEmptyState,
  EnterpriseErrorState,
  EnterpriseStatusBadge,
  EnterpriseTableSurface,
  EnterpriseToolbar,
} from "@/components/shared/enterprise-ui"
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
import { useQuotations } from "@/features/sales/hooks"
import { QUOTATION_STATUS_OPTIONS, SALES_ROUTES } from "@/features/sales/constants"
import { cn, formatDate, formatCurrency, useDebounce } from "@/lib"
import { SalesQuotationStatus } from "@/features/sales/types"

interface QuotationListProps {
  className?: string
}

export function QuotationList({ className }: QuotationListProps) {
  const router = useRouter()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState<SalesQuotationStatus | "all">("all")
  const [search, setSearch] = useState("")
  const debouncedSearch = useDebounce(search, 300)
  const pageSize = 20

  const { data, isLoading, isError, refetch } = useQuotations({
    page,
    limit: pageSize,
    offset: (page - 1) * pageSize,
    status: status === "all" ? undefined : status,
    search: debouncedSearch || undefined,
  })

  const quotations = data?.items || []
  const totalPages = data?.pages || 1

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <div className="flex gap-3">
          <Skeleton className="h-10 flex-1" />
          <Skeleton className="h-10 w-36" />
        </div>
        <Skeleton className="h-80 w-full" />
      </div>
    )
  }

  if (isError) {
    return <EnterpriseErrorState title="Failed to load quotations" onRetry={() => refetch()} />
  }

  return (
    <div className={cn("space-y-4", className)}>
      <EnterpriseToolbar>
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search quotations..."
            className="pl-9"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select value={status} onValueChange={(value) => {
          setStatus(value as SalesQuotationStatus | "all")
          setPage(1)
        }}>
          <SelectTrigger className="w-full sm:w-40">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            {QUOTATION_STATUS_OPTIONS.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </EnterpriseToolbar>

      {quotations.length === 0 ? (
        <EnterpriseEmptyState
          icon={FileText}
          title="No quotations"
          description={search || status !== "all" ? "Try adjusting your filters." : "Create the first quotation."}
        />
      ) : (
        <>
          <EnterpriseTableSurface>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Quotation #</TableHead>
                  <TableHead>Customer</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Total</TableHead>
                  <TableHead>Valid Until</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {quotations.map((quotation) => (
                    <TableRow
                      key={quotation.id}
                      className="cursor-pointer hover:bg-muted/50"
                      onClick={() => router.push(SALES_ROUTES.QUOTATION_DETAIL(quotation.id))}
                    >
                      <TableCell className="font-medium">{quotation.quotation_number}</TableCell>
                      <TableCell>{quotation.customer_name || quotation.customer_id.slice(0, 8)}</TableCell>
                      <TableCell>{formatDate(quotation.created_at)}</TableCell>
                      <TableCell className="font-medium">{formatCurrency(quotation.total)}</TableCell>
                      <TableCell>{quotation.valid_until ? formatDate(quotation.valid_until) : "-"}</TableCell>
                      <TableCell>
                        <EnterpriseStatusBadge status={quotation.status} />
                      </TableCell>
                      <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => router.push(SALES_ROUTES.QUOTATION_DETAIL(quotation.id))}>
                              <Eye className="mr-2 h-4 w-4" />
                              View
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
        </>
      )}
    </div>
  )
}
