"use client"

import { DollarSign } from "lucide-react"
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
import { useProductPrices } from "@/features/catalog/hooks"
import { cn, formatCurrency } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"
import type { DecimalValue } from "@/features/catalog/types"

interface PriceListEntryListProps {
  className?: string
  productId: string
}

function decimalToNumber(value: DecimalValue | null | undefined): number {
  if (value === null || value === undefined) return 0
  const numberValue = typeof value === "number" ? value : Number(value)
  return Number.isFinite(numberValue) ? numberValue : 0
}

export function PriceListEntryList({ className, productId }: PriceListEntryListProps) {
  const { currentOrganization } = useOrganizationStore()
  const { data: prices, isLoading, isError, refetch } = useProductPrices(
    productId,
    currentOrganization?.id || "",
    undefined
  )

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
    return <EnterpriseErrorState title="Failed to load prices" onRetry={() => refetch()} />
  }

  if (!prices || prices.length === 0) {
    return (
      <EnterpriseEmptyState
        icon={DollarSign}
        title="No prices found"
        description="This product has not been added to any price list."
      />
    )
  }

  return (
    <div className={cn("space-y-3", className)}>
      <EnterpriseTableSurface>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Price List</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Compare At</TableHead>
              <TableHead>Tax</TableHead>
              <TableHead>Min Qty</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {prices.map((price) => (
              <TableRow key={price.price_list_id}>
                <TableCell className="font-medium">{price.price_list_name}</TableCell>
                <TableCell>{formatCurrency(decimalToNumber(price.price), price.currency)}</TableCell>
                <TableCell className="text-muted-foreground">
                  {price.compare_at_price ? formatCurrency(decimalToNumber(price.compare_at_price), price.currency) : "—"}
                </TableCell>
                <TableCell>
                  <EnterpriseStatusBadge status={price.tax_inclusive ? "confirmed" : "pending"} label={price.tax_inclusive ? "Tax Inclusive" : "Tax Exclusive"} />
                </TableCell>
                <TableCell>{price.min_quantity.toLocaleString()}</TableCell>
                <TableCell>
                  <EnterpriseStatusBadge status="active" label="Active" />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </EnterpriseTableSurface>
    </div>
  )
}
