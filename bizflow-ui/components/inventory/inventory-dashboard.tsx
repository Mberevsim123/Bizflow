"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { AlertCircle, Boxes, ClipboardList, Package, Plus, RotateCw, Sparkles, Truck, Warehouse } from "lucide-react"
import { useAgentAction, type AgentAnalysisResult } from "@/features/ai"
import { useAlerts, useCounts, useMovements, useStockBalances, useTransfers } from "@/features/inventory/hooks"
import { INVENTORY_ROUTES } from "@/features/inventory/constants"
import { useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { useToast } from "@/hooks/use-toast"
import { cn } from "@/lib/utils"
import { InventoryAIAnalysis } from "./inventory-ai-analysis"
import {
  InventoryListSkeleton,
  InventoryMetricCard,
  InventoryPageHeader,
  InventorySectionCard,
  formatInventoryNumber,
} from "./inventory-ui"

interface InventoryDashboardProps {
  className?: string
}

const createActions = [
  {
    label: "Adjust Stock",
    icon: Package,
    route: INVENTORY_ROUTES.BALANCES_ADJUST,
  },
  {
    label: "New Movement",
    icon: RotateCw,
    route: INVENTORY_ROUTES.MOVEMENTS_CREATE,
  },
  {
    label: "New Transfer",
    icon: Truck,
    route: INVENTORY_ROUTES.TRANSFERS_CREATE,
  },
  {
    label: "New Reservation",
    icon: Package,
    route: INVENTORY_ROUTES.RESERVATIONS_CREATE,
  },
  {
    label: "New Count",
    icon: ClipboardList,
    route: INVENTORY_ROUTES.COUNTS_CREATE,
  },
] as const

const moduleLinks = [
  {
    label: "Stock Balances",
    icon: Boxes,
    route: INVENTORY_ROUTES.BALANCES,
  },
  {
    label: "Movements",
    icon: RotateCw,
    route: INVENTORY_ROUTES.MOVEMENTS,
  },
  {
    label: "Transfers",
    icon: Truck,
    route: INVENTORY_ROUTES.TRANSFERS,
  },
  {
    label: "Reservations",
    icon: Package,
    route: INVENTORY_ROUTES.RESERVATIONS,
  },
  {
    label: "Counts",
    icon: ClipboardList,
    route: INVENTORY_ROUTES.COUNTS,
  },
  {
    label: "Alerts",
    icon: AlertCircle,
    route: INVENTORY_ROUTES.ALERTS,
  },
] as const

export function InventoryDashboard({ className }: InventoryDashboardProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const { toast } = useToast()
  const agentAction = useAgentAction()
  const [inventoryAnalysis, setInventoryAnalysis] = useState<AgentAnalysisResult | null>(null)

  const { data: balancesData, isLoading: balancesLoading } = useStockBalances({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 50,
  })
  const { data: alertsData, isLoading: alertsLoading } = useAlerts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
    unresolved_only: true,
  })
  const { data: movementsData, isLoading: movementsLoading } = useMovements({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
  })
  const { data: transfersData, isLoading: transfersLoading } = useTransfers({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
  })
  const { data: countsData, isLoading: countsLoading } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
    status: "in_progress",
  })

  const isLoading = balancesLoading || alertsLoading || movementsLoading || transfersLoading || countsLoading
  const balances = balancesData?.items || []
  const available = balances.reduce((sum, balance) => sum + balance.quantity_available, 0)
  const reserved = balances.reduce((sum, balance) => sum + balance.quantity_reserved, 0)

  const handleAnalyzeInventory = async () => {
    const response = await agentAction.mutateAsync({
      context: {
        domain: "inventory",
        resource: "inventory",
        action: "analyze_dashboard",
        route: "/inventory",
        routeId: "inventory.dashboard",
      },
      input: {
        metrics: {
          products_in_stock: balancesData?.total || 0,
          available_units: available,
          reserved_units: reserved,
          active_alerts: alertsData?.total || 0,
          movements: movementsData?.total || 0,
          transfers: transfersData?.total || 0,
          counts_in_progress: countsData?.total || 0,
        },
        visible_balances: balances.slice(0, 20).map((balance) => ({
          id: balance.id,
          product_id: balance.product_id,
          product_name: balance.product_name,
          product_sku: balance.product_sku,
          warehouse_id: balance.warehouse_id,
          warehouse_name: balance.warehouse_name,
          quantity_on_hand: balance.quantity_on_hand,
          quantity_reserved: balance.quantity_reserved,
          quantity_available: balance.quantity_available,
          reorder_point: balance.reorder_point,
          safety_stock: balance.safety_stock,
        })),
      },
      prompt:
        'Analyze the inventory dashboard context. Return only JSON: {"status":"success","type":"analysis","resource":"inventory","summary":"...","data":{"signals":[],"risks":[],"next_actions":[]}}.',
    })

    if (response.result.type === "analysis") {
      setInventoryAnalysis(response.result)
      toast.success("Inventory analysis ready")
      return
    }

    toast.error("Inventory analysis unavailable", response.result.message || "The agent did not return a dashboard analysis.")
  }

  if (isLoading) return <InventoryListSkeleton />

  return (
    <div className={cn("space-y-6", className)}>
      <InventoryPageHeader
        title="Inventory"
        icon={Warehouse}
        actions={
          <>
            <Button variant="outline" onClick={handleAnalyzeInventory} disabled={agentAction.isPending}>
              <Sparkles className="mr-2 h-4 w-4" />
              {agentAction.isPending ? "Analyzing..." : "Analyze Inventory"}
            </Button>
            <Button onClick={() => router.push(INVENTORY_ROUTES.BALANCES_ADJUST)}>
              <Package className="mr-2 h-4 w-4" />
              Adjust Stock
            </Button>
            <Button variant="outline" onClick={() => router.push(INVENTORY_ROUTES.MOVEMENTS_CREATE)}>
              <Plus className="mr-2 h-4 w-4" />
              New Movement
            </Button>
          </>
        }
      />

      {inventoryAnalysis && <InventoryAIAnalysis title="Inventory Intelligence" analysis={inventoryAnalysis} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <InventoryMetricCard label="Products In Stock" value={formatInventoryNumber(balancesData?.total || 0)} icon={Boxes} />
        <InventoryMetricCard label="Available Units" value={formatInventoryNumber(available)} icon={Package} tone="success" />
        <InventoryMetricCard label="Reserved Units" value={formatInventoryNumber(reserved)} icon={ClipboardList} tone="warning" />
        <InventoryMetricCard label="Active Alerts" value={formatInventoryNumber(alertsData?.total || 0)} icon={AlertCircle} tone={(alertsData?.total || 0) > 0 ? "danger" : "default"} />
        <InventoryMetricCard label="Counts In Progress" value={formatInventoryNumber(countsData?.total || 0)} icon={ClipboardList} tone="info" />
      </div>

      <div className="grid gap-6 xl:grid-cols-12">
        <InventorySectionCard title="Operations" icon={Plus} className="xl:col-span-7">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {createActions.map((action) => {
              const Icon = action.icon

              return (
                <button
                  key={action.label}
                  type="button"
                  onClick={() => router.push(action.route)}
                  className="group flex h-16 items-center gap-3 rounded-md border bg-background px-4 text-left transition-colors hover:border-primary/40 hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-card">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </span>
                  <span className="min-w-0 text-sm font-semibold">
                    {action.label}
                  </span>
                </button>
              )
            })}
          </div>
        </InventorySectionCard>

        <InventorySectionCard title="Module Activity" icon={ClipboardList} className="xl:col-span-5">
          <div className="grid gap-4 sm:grid-cols-3">
            <InventoryMetricCard label="Movements" value={formatInventoryNumber(movementsData?.total || 0)} icon={Truck} />
            <InventoryMetricCard label="Transfers" value={formatInventoryNumber(transfersData?.total || 0)} icon={Warehouse} />
            <InventoryMetricCard label="Alerts" value={formatInventoryNumber(alertsData?.total || 0)} icon={AlertCircle} tone={(alertsData?.total || 0) > 0 ? "danger" : "success"} />
          </div>
        </InventorySectionCard>
      </div>

      <InventorySectionCard title="Pages" icon={Warehouse}>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {moduleLinks.map((link) => {
            const Icon = link.icon

            return (
              <button
                key={link.label}
                type="button"
                onClick={() => router.push(link.route)}
                className="group flex h-16 items-center gap-3 rounded-md border bg-background px-4 text-left transition-colors hover:border-primary/40 hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-card">
                  <Icon className="h-4 w-4 text-muted-foreground" />
                </span>
                <span className="min-w-0 text-sm font-semibold">
                  {link.label}
                </span>
              </button>
            )
          })}
        </div>
      </InventorySectionCard>
    </div>
  )
}
