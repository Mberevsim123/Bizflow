"use client"

import { useParams, useRouter } from "next/navigation"
import type { Route } from "next"
import { ArrowLeft, RefreshCw } from "lucide-react"
import { format } from "date-fns"
import { useCounts } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { COUNT_STATUSES, COUNT_STATUS_COLORS } from "@/features/inventory/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"

export default function CountDetailPage() {
  const params = useParams()
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const countId = params.id as string

  const { data, isLoading, refetch } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
  })

  const count = data?.items?.find((c) => c.id === countId)

  if (isLoading) {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!count) {
    return (
      <div className="container mx-auto py-6 text-center">
        <p className="text-destructive">Count not found</p>
        <Button variant="outline" onClick={() => router.push("/inventory/counts" as Route)} className="mt-4">
          Back to Counts
        </Button>
      </div>
    )
  }

  const statusColor = COUNT_STATUS_COLORS[count.status] || "bg-gray-100 text-gray-700"
  const statusLabel = COUNT_STATUSES.find((s) => s.value === count.status)?.label || count.status

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => router.push("/inventory/counts" as Route)}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">Count #{count.count_number}</h1>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">{count.warehouse_name || "Unknown Warehouse"}</span>
              <Badge className={statusColor}>{statusLabel}</Badge>
            </div>
          </div>
        </div>
        <Button variant="outline" onClick={() => refetch()}>
          <RefreshCw className="h-4 w-4" />
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Count Details</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="grid gap-2 sm:grid-cols-2">
            <div>
              <p className="text-sm text-muted-foreground">Type</p>
              <p className="font-medium capitalize">{count.count_type}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Status</p>
              <Badge className={statusColor}>{statusLabel}</Badge>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Created</p>
              <p className="font-medium">{format(new Date(count.created_at), "MMM d, yyyy HH:mm")}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Scheduled</p>
              <p className="font-medium">
                {count.scheduled_date ? format(new Date(count.scheduled_date), "MMM d, yyyy") : "Not scheduled"}
              </p>
            </div>
          </div>
          {count.description && (
            <div>
              <p className="text-sm text-muted-foreground">Description</p>
              <p>{count.description}</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Items</CardTitle>
          <p className="text-sm text-muted-foreground">{count.items?.length || 0} items in this count</p>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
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
                  const difference = item.counted_quantity !== null ? item.counted_quantity - item.system_quantity : null
                  const isMatched = difference === 0
                  const isCounted = item.counted_quantity !== null

                  return (
                    <TableRow key={item.id}>
                      <TableCell>
                        <div>
                          <p className="font-medium">{item.product_name || "Unknown Product"}</p>
                          {item.product_sku && (
                            <p className="text-xs text-muted-foreground">SKU: {item.product_sku}</p>
                          )}
                        </div>
                      </TableCell>
                      <TableCell>{item.system_quantity}</TableCell>
                      <TableCell>
                        {isCounted ? item.counted_quantity : <span className="text-muted-foreground">Not counted</span>}
                      </TableCell>
                      <TableCell>
                        {isCounted ? (
                          <span className={difference === 0 ? "text-green-600" : "text-yellow-600"}>
                            {difference !== null && difference > 0 ? "+" : ""}
                            {difference}
                          </span>
                        ) : (
                          <span className="text-muted-foreground">-</span>
                        )}
                      </TableCell>
                      <TableCell>
                        <Badge variant={isCounted ? (isMatched ? "success" : "warning") : "secondary"}>
                          {isCounted ? (isMatched ? "Matched" : "Needs Review") : "Pending"}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}