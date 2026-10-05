"use client"

import { useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { AlertTriangle, Boxes, Package, RefreshCw, Search, SlidersHorizontal, Sparkles, Warehouse } from "lucide-react"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { useStockBalances } from "@/features/inventory/hooks"
import { useOrganizationStore } from "@/stores"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useToast } from "@/hooks/use-toast"
import { cn } from "@/lib/utils"
import { getStockStatus, getStockStatusLabel } from "@/lib/inventory-helpers"
import { InventoryAIAnalysis } from "./inventory-ai-analysis"
import {
  InventoryEmptyState,
  InventoryErrorState,
  InventoryListSkeleton,
  InventoryMetricCard,
  InventoryPageHeader,
  InventorySectionCard,
  InventoryStatusBadge,
  formatInventoryNumber,
} from "./inventory-ui"

interface StockBalanceListProps {
  className?: string
  warehouseId?: string
}

export function StockBalanceList({ className, warehouseId }: StockBalanceListProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const { toast } = useToast()
  const agentAction = useAgentAction()
  const [searchQuery, setSearchQuery] = useState("")
  const [lowStockOnly, setLowStockOnly] = useState(false)
  const [stockAnalysis, setStockAnalysis] = useState<AgentAnalysisResult | null>(null)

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
      balance.warehouse_name?.toLowerCase().includes(query) ||
      balance.variant_name?.toLowerCase().includes(query)
    )
  })

  const summary = useMemo(
    () =>
      filteredBalances.reduce(
        (acc, balance) => ({
          onHand: acc.onHand + balance.quantity_on_hand,
          reserved: acc.reserved + balance.quantity_reserved,
          available: acc.available + balance.quantity_available,
          lowStock:
            acc.lowStock +
            (getStockStatus(balance.quantity_on_hand, balance.reorder_point, balance.safety_stock) === "low_stock" ? 1 : 0),
        }),
        { onHand: 0, reserved: 0, available: 0, lowStock: 0 }
      ),
    [filteredBalances]
  )

  const handleAnalyzeStock = async () => {
    const response = await agentAction.mutateAsync({
      context: {
        domain: "inventory",
        resource: "stock_balance",
        action: "analyze_stock_levels",
        route: "/inventory/balances",
        routeId: "inventory.balances",
        selectedResourceIds: filteredBalances.map((balance) => balance.id),
        formContext: {
          warehouse_id: warehouseId,
          low_stock_only: lowStockOnly,
          search: searchQuery,
        },
      },
      input: {
        filters: {
          warehouse_id: warehouseId,
          low_stock_only: lowStockOnly,
          search: searchQuery,
        },
        summary,
        balances: filteredBalances.slice(0, 50).map((balance) => ({
          id: balance.id,
          product_id: balance.product_id,
          product_name: balance.product_name,
          product_sku: balance.product_sku,
          warehouse_id: balance.warehouse_id,
          warehouse_name: balance.warehouse_name,
          variant_id: balance.variant_id,
          variant_name: balance.variant_name,
          quantity_on_hand: balance.quantity_on_hand,
          quantity_reserved: balance.quantity_reserved,
          quantity_available: balance.quantity_available,
          reorder_point: balance.reorder_point,
          safety_stock: balance.safety_stock,
          stock_status: getStockStatus(balance.quantity_on_hand, balance.reorder_point, balance.safety_stock),
        })),
      },
      prompt:
        'Analyze these stock balances for replenishment risk, reservation pressure, and operational next steps. Return only JSON: {"status":"success","type":"analysis","resource":"stock_balance","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]}}.',
    })

    if (response.result.type === "analysis") {
      setStockAnalysis(response.result)
      toast.success("Stock analysis ready")
      return
    }

    toast.error("Stock analysis unavailable", response.result.message || "The agent did not return stock analysis.")
  }

  if (isLoading) return <InventoryListSkeleton />

  if (error) {
    return <InventoryErrorState title="Failed to load stock balances" onRetry={() => refetch()} />
  }

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Stock Balances"
        description="Monitor available, reserved, and on-hand quantities across warehouses."
        icon={Warehouse}
        actions={
          <>
            <Button variant="outline" onClick={handleAnalyzeStock} disabled={agentAction.isPending || filteredBalances.length === 0}>
              <Sparkles className="mr-2 h-4 w-4" />
              {agentAction.isPending ? "Analyzing..." : "Analyze Stock"}
            </Button>
            <PermissionGuard permission="inventory.stock.adjust">
              <Button onClick={() => router.push("/inventory/balances/adjust" as Route)}>
                <Package className="mr-2 h-4 w-4" />
                Adjust Stock
              </Button>
            </PermissionGuard>
            <Button variant="outline" size="icon" aria-label="Refresh balances" onClick={() => refetch()}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </>
        }
      />

      {stockAnalysis && <InventoryAIAnalysis title="Stock Intelligence" analysis={stockAnalysis} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <InventoryMetricCard label="Products" value={formatInventoryNumber(data?.total || 0)} icon={Boxes} />
        <InventoryMetricCard label="On Hand" value={formatInventoryNumber(summary.onHand)} icon={Package} />
        <InventoryMetricCard label="Available" value={formatInventoryNumber(summary.available)} icon={Warehouse} tone="success" />
        <InventoryMetricCard label="Low Stock" value={formatInventoryNumber(summary.lowStock)} icon={AlertTriangle} tone={summary.lowStock > 0 ? "warning" : "default"} />
      </div>

      <InventorySectionCard
        title="Inventory Levels"
        icon={Boxes}
        action={
          <Button
            variant={lowStockOnly ? "default" : "outline"}
            size="sm"
            onClick={() => setLowStockOnly(!lowStockOnly)}
          >
            <SlidersHorizontal className="mr-2 h-4 w-4" />
            {lowStockOnly ? "All Stock" : "Low Stock"}
          </Button>
        }
      >
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative w-full sm:max-w-sm">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search product, SKU, variant, or warehouse"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              className="pl-9"
            />
          </div>
        </div>

        {filteredBalances.length === 0 ? (
          <InventoryEmptyState
            icon={Package}
            title="No stock balances found"
            description="No inventory balances match the current filters."
            action={
              <PermissionGuard permission="inventory.stock.adjust">
                <Button variant="outline" onClick={() => router.push("/inventory/balances/adjust" as Route)}>
                  Adjust Stock
                </Button>
              </PermissionGuard>
            }
          />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="min-w-56">Product</TableHead>
                <TableHead>Warehouse</TableHead>
                <TableHead>Variant</TableHead>
                <TableHead>On Hand</TableHead>
                <TableHead>Reserved</TableHead>
                <TableHead>Available</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredBalances.map((balance) => {
                const stockStatus = getStockStatus(balance.quantity_on_hand, balance.reorder_point, balance.safety_stock)

                return (
                  <TableRow key={balance.id}>
                    <TableCell>
                      <div className="min-w-0">
                        <p className="font-medium">{balance.product_name || "Unknown product"}</p>
                        <p className="break-all font-mono text-xs text-muted-foreground">{balance.product_sku || balance.product_id}</p>
                      </div>
                    </TableCell>
                    <TableCell>{balance.warehouse_name || balance.warehouse_id}</TableCell>
                    <TableCell>{balance.variant_name || "Default product"}</TableCell>
                    <TableCell>{formatInventoryNumber(balance.quantity_on_hand)}</TableCell>
                    <TableCell>{formatInventoryNumber(balance.quantity_reserved)}</TableCell>
                    <TableCell className="font-semibold">{formatInventoryNumber(balance.quantity_available)}</TableCell>
                    <TableCell>
                      <InventoryStatusBadge status={stockStatus} label={getStockStatusLabel(stockStatus)} />
                    </TableCell>
                    <TableCell className="text-right">
                      <PermissionGuard permission="inventory.stock.adjust">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() =>
                            router.push(
                              `/inventory/balances/adjust?product_id=${balance.product_id}&warehouse_id=${balance.warehouse_id}` as Route
                            )
                          }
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
        )}
      </InventorySectionCard>
    </div>
  )
}
