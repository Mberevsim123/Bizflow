"use client"

import { useParams, useRouter } from "next/navigation"
import type { Route } from "next"
import { ArrowLeft, ClipboardList, PackageCheck, RefreshCw } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { EnterprisePage, EnterpriseSection, EnterpriseTableSurface } from "@/components/shared/enterprise-ui"
import {
  InventoryEmptyState,
  InventoryMetricCard,
  InventoryPageHeader,
  InventoryStatusBadge,
  formatInventoryDate,
  formatInventoryLabel,
  formatInventoryNumber,
} from "@/components/inventory/inventory-ui"
import { useCounts } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"

export default function CountDetailPage() {
  const params = useParams()
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const countId = params.id as string

  const { data, isLoading, refetch } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 100,
  })

  const count = data?.items?.find((item) => item.id === countId)

  if (isLoading) {
    return (
      <EnterprisePage>
        <Skeleton className="h-24 w-full rounded-md" />
        <Skeleton className="h-28 w-full rounded-md" />
        <Skeleton className="h-72 w-full rounded-md" />
      </EnterprisePage>
    )
  }

  if (!count) {
    return (
      <EnterprisePage>
        <InventoryEmptyState
          icon={ClipboardList}
          title="Count not found"
          description="The selected inventory count is unavailable or outside the current business workspace."
          action={
            <Button variant="outline" onClick={() => router.push("/inventory/counts" as Route)}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Counts
            </Button>
          }
        />
      </EnterprisePage>
    )
  }

  const countedItems = count.items?.filter((item) => item.counted_quantity !== null).length || 0
  const varianceItems =
    count.items?.filter((item) => item.counted_quantity !== null && item.counted_quantity !== item.system_quantity)
      .length || 0

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title={`Count ${count.count_number}`}
        description={count.warehouse_name || "Inventory count"}
        icon={ClipboardList}
        actions={
          <>
            <Button variant="outline" onClick={() => router.push("/inventory/counts" as Route)}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Counts
            </Button>
            <Button variant="outline" onClick={() => refetch()}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Refresh
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <InventoryMetricCard label="Status" value={<InventoryStatusBadge status={count.status} />} icon={ClipboardList} />
        <InventoryMetricCard label="Items" value={formatInventoryNumber(count.items?.length || 0)} icon={PackageCheck} />
        <InventoryMetricCard label="Counted" value={formatInventoryNumber(countedItems)} icon={PackageCheck} tone="info" />
        <InventoryMetricCard label="Variance" value={formatInventoryNumber(varianceItems)} icon={PackageCheck} tone={varianceItems > 0 ? "warning" : "success"} />
      </div>

      <EnterpriseSection title="Count Details" icon={ClipboardList}>
        <div className="grid gap-4 rounded-md border bg-background p-4 sm:grid-cols-2 lg:grid-cols-4">
          <Detail label="Type" value={formatInventoryLabel(count.count_type)} />
          <Detail label="Created" value={formatInventoryDate(count.created_at)} />
          <Detail label="Scheduled" value={formatInventoryDate(count.scheduled_date)} />
          <Detail label="Warehouse" value={count.warehouse_name || "Unknown Warehouse"} />
          {count.description && <Detail className="sm:col-span-2 lg:col-span-4" label="Description" value={count.description} />}
        </div>
      </EnterpriseSection>

      <EnterpriseSection title="Items" description={`${formatInventoryNumber(count.items?.length || 0)} items in this count`} icon={PackageCheck}>
        <EnterpriseTableSurface>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Product</TableHead>
                <TableHead>System Qty</TableHead>
                <TableHead>Counted Qty</TableHead>
                <TableHead>Difference</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {count.items?.map((item) => {
                const isCounted = item.counted_quantity !== null
                const difference = isCounted ? Number(item.counted_quantity) - item.system_quantity : null
                const isMatched = difference === 0

                return (
                  <TableRow key={item.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{item.product_name || "Unknown Product"}</p>
                        {item.product_sku && <p className="text-xs text-muted-foreground">SKU: {item.product_sku}</p>}
                      </div>
                    </TableCell>
                    <TableCell>{formatInventoryNumber(item.system_quantity)}</TableCell>
                    <TableCell>{isCounted ? formatInventoryNumber(Number(item.counted_quantity)) : "Not counted"}</TableCell>
                    <TableCell>
                      {difference === null ? (
                        <span className="text-muted-foreground">-</span>
                      ) : (
                        <span className={difference === 0 ? "text-emerald-700 dark:text-emerald-300" : "text-amber-700 dark:text-amber-300"}>
                          {difference > 0 ? "+" : ""}
                          {formatInventoryNumber(difference)}
                        </span>
                      )}
                    </TableCell>
                    <TableCell>
                      <InventoryStatusBadge
                        status={isCounted ? (isMatched ? "matched" : "needs_review") : "pending"}
                        label={isCounted ? (isMatched ? "Matched" : "Needs Review") : "Pending"}
                      />
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </EnterpriseTableSurface>
      </EnterpriseSection>
    </EnterprisePage>
  )
}

function Detail({ label, value, className }: { label: string; value: string; className?: string }) {
  return (
    <div className={className}>
      <p className="text-xs font-medium uppercase tracking-normal text-muted-foreground">{label}</p>
      <p className="mt-1 text-sm font-medium text-foreground">{value}</p>
    </div>
  )
}
