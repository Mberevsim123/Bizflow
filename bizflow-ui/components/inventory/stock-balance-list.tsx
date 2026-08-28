"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { Search, Filter, Package, RefreshCw } from "lucide-react"
import { useStockBalances } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"
import { getStockStatus, getStockStatusLabel, getStockStatusColor, formatQuantity } from "@/lib/inventory-helpers"

interface StockBalanceListProps {
  className?: string
  warehouseId?: string
}

export function StockBalanceList({ className, warehouseId }: StockBalanceListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const [searchQuery, setSearchQuery] = useState("")
  const [lowStockOnly, setLowStockOnly] = useState(false)

  const { data, isLoading, error, refetch } = useStockBalances({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
    warehouse_id: warehouseId,
    low_stock_only: lowStockOnly,
  })

  const balances = data?.items || []

  const filteredBalances = balances.filter((balance) => {
    if (!searchQuery.trim()) return true
    const query = searchQuery.toLowerCase().trim()
    return (
      balance.product_name?.toLowerCase().includes(query) ||
      balance.product_sku?.toLowerCase().includes(query) ||
      balance.warehouse_name?.toLowerCase().includes(query)
    )
  })

  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load stock balances</p>
        <Button variant="outline" onClick={() => refetch()} className="mt-4">
          <RefreshCw className="mr-2 h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold">Stock Balances</h2>
          <p className="text-muted-foreground">View current inventory levels across warehouses</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.stock.adjust">
            <Button onClick={() => router.push("/inventory/balances/adjust" as Route)}>
              <Package className="mr-2 h-4 w-4" />
              Adjust Stock
            </Button>
          </PermissionGuard>
          <Button variant="outline" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search by product or warehouse..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8"
          />
        </div>
        <Button
          variant={lowStockOnly ? "default" : "outline"}
          onClick={() => setLowStockOnly(!lowStockOnly)}
          className="gap-2"
        >
          <Filter className="h-4 w-4" />
          {lowStockOnly ? "All Stock" : "Low Stock Only"}
        </Button>
      </div>

      {filteredBalances.length === 0 ? (
        <Card className="p-8 text-center">
          <Package className="mx-auto h-12 w-12 text-muted-foreground/50" />
          <p className="mt-4 text-muted-foreground">No stock balances found</p>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>On Hand</TableHead>
                <TableHead>Reserved</TableHead>
                <TableHead>Available</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredBalances.map((balance) => {
                const stockStatus = getStockStatus(
                  balance.quantity_on_hand,
                  balance.reorder_point,
                  balance.safety_stock
                )

                return (
                  <TableRow key={balance.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{balance.product_name || "Unknown Product"}</p>
                        {balance.product_sku && (
                          <p className="text-xs text-muted-foreground">SKU: {balance.product_sku}</p>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{balance.warehouse_name || "Unknown"}</TableCell>
                    <TableCell>{formatQuantity(balance.quantity_on_hand)}</TableCell>
                    <TableCell>{formatQuantity(balance.quantity_reserved)}</TableCell>
                    <TableCell>
                      <span className="font-semibold">{formatQuantity(balance.quantity_available)}</span>
                    </TableCell>
                    <TableCell>
                      <Badge className={getStockStatusColor(stockStatus)}>
                        {getStockStatusLabel(stockStatus)}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <PermissionGuard permission="inventory.stock.adjust">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => router.push(`/inventory/balances/adjust?product_id=${balance.product_id}&warehouse_id=${balance.warehouse_id}` as Route)}
                        >
                          Adjust
                        </Button>
                      </PermissionGuard>
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}