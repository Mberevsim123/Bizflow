"use client"

import { useRouter } from "next/navigation"
import type { Route } from "next"
import { Package, Warehouse, AlertCircle, Box, Truck, ClipboardList } from "lucide-react"
import { useOrganizationStore } from "@/stores"
import { useStockBalances, useAlerts, useMovements, useCounts } from "@/features/inventory/hooks"
import { INVENTORY_ROUTES } from "@/features/inventory/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

interface InventoryDashboardProps {
  className?: string
}

export function InventoryDashboard({ className }: InventoryDashboardProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()

  const { data: balancesData, isLoading: balancesLoading } = useStockBalances({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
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

  const { data: countsData, isLoading: countsLoading } = useCounts({
    organization_id: currentOrganization?.id || "",
    page: 1,
    page_size: 1,
    status: "in_progress",
  })

  const isLoading = balancesLoading || alertsLoading || movementsLoading || countsLoading

  const totalItems = balancesData?.total || 0
  const unresolvedAlerts = alertsData?.total || 0
  const totalMovements = movementsData?.total || 0
  const activeCounts = countsData?.total || 0

  if (isLoading) {
    return (
      <div className={cn("space-y-6", className)}>
        <Skeleton className="h-10 w-48" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-32 w-full" />
          ))}
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      </div>
    )
  }

  return (
    <div className={cn("space-y-6", className)}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Inventory Dashboard</h1>
          <p className="text-muted-foreground">Overview of your inventory across all warehouses</p>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="inventory.stock.adjust">
            <Button onClick={() => router.push("/inventory/balances/adjust" as Route)}>
              <Package className="mr-2 h-4 w-4" />
              Adjust Stock
            </Button>
          </PermissionGuard>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Products</CardTitle>
            <Box className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalItems}</div>
            <p className="text-xs text-muted-foreground">Products in inventory</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Alerts</CardTitle>
            <AlertCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{unresolvedAlerts}</div>
            <p className="text-xs text-muted-foreground">Unresolved low stock alerts</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Movements</CardTitle>
            <Truck className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalMovements}</div>
            <p className="text-xs text-muted-foreground">Total inventory movements</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Counts</CardTitle>
            <ClipboardList className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{activeCounts}</div>
            <p className="text-xs text-muted-foreground">Counts in progress</p>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Quick Actions</CardTitle>
            <CardDescription>Common inventory tasks</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <PermissionGuard permission="inventory.stock.adjust">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push("/inventory/balances/adjust" as Route)}
              >
                <Package className="h-4 w-4" />
                Adjust Stock
              </Button>
            </PermissionGuard>

            <PermissionGuard permission="inventory.movement.create">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(INVENTORY_ROUTES.MOVEMENTS_CREATE)}
              >
                <Truck className="h-4 w-4" />
                Create Movement
              </Button>
            </PermissionGuard>

            <PermissionGuard permission="inventory.transfer.create">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(INVENTORY_ROUTES.TRANSFERS_CREATE)}
              >
                <Warehouse className="h-4 w-4" />
                Create Transfer
              </Button>
            </PermissionGuard>

            <PermissionGuard permission="inventory.count.create">
              <Button
                variant="outline"
                className="w-full justify-start gap-2"
                onClick={() => router.push(INVENTORY_ROUTES.COUNTS_CREATE)}
              >
                <ClipboardList className="h-4 w-4" />
                Create Count
              </Button>
            </PermissionGuard>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Quick Links</CardTitle>
            <CardDescription>Navigate to inventory sections</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button
              variant="ghost"
              className="w-full justify-start gap-2"
              onClick={() => router.push(INVENTORY_ROUTES.BALANCES)}
            >
              <Box className="h-4 w-4" />
              Stock Balances
            </Button>

            <Button
              variant="ghost"
              className="w-full justify-start gap-2"
              onClick={() => router.push(INVENTORY_ROUTES.MOVEMENTS)}
            >
              <Truck className="h-4 w-4" />
              Movements
            </Button>

            <Button
              variant="ghost"
              className="w-full justify-start gap-2"
              onClick={() => router.push(INVENTORY_ROUTES.TRANSFERS)}
            >
              <Warehouse className="h-4 w-4" />
              Transfers
            </Button>

            <Button
              variant="ghost"
              className="w-full justify-start gap-2"
              onClick={() => router.push(INVENTORY_ROUTES.COUNTS)}
            >
              <ClipboardList className="h-4 w-4" />
              Counts
            </Button>

            <Button
              variant="ghost"
              className="w-full justify-start gap-2"
              onClick={() => router.push(INVENTORY_ROUTES.ALERTS)}
            >
              <AlertCircle className="h-4 w-4" />
              Alerts
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}