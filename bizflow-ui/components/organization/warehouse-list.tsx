"use client"

import { useState } from "react"
import { Edit, MapPin, Plus, RotateCw, Warehouse } from "lucide-react"
import { useWarehouses } from "@/features/organization/hooks"
import { WAREHOUSE_TYPES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"
import { WarehouseForm } from "./warehouse-form"

interface WarehouseListProps {
  organizationId: string
  className?: string
}

export function WarehouseList({ organizationId, className }: WarehouseListProps) {
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [editingWarehouseId, setEditingWarehouseId] = useState<string | null>(null)

  const { data, isLoading, error, refetch } = useWarehouses(organizationId)
  const warehouses = data?.items || []
  const total = data?.total ?? warehouses.length

  const getWarehouseTypeLabel = (type: string) => {
    const found = WAREHOUSE_TYPES.find((t) => t.value === type)
    return found?.label || type
  }

  const handleSuccess = () => {
    setShowCreateForm(false)
    setEditingWarehouseId(null)
    refetch()
  }

  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, index) => (
          <Skeleton key={index} className="h-12 w-full" />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <Warehouse className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium text-destructive">Failed to load warehouses</p>
        <Button variant="outline" size="sm" onClick={() => refetch()} className="mt-4 gap-2">
          <RotateCw className="h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  if (showCreateForm) {
    return (
      <WarehouseForm
        organizationId={organizationId}
        mode="create"
        onSuccess={handleSuccess}
        onCancel={() => setShowCreateForm(false)}
      />
    )
  }

  const editingWarehouse = warehouses.find((w) => w.id === editingWarehouseId)
  if (editingWarehouseId && editingWarehouse) {
    return (
      <WarehouseForm
        organizationId={organizationId}
        initialData={editingWarehouse}
        mode="edit"
        onSuccess={handleSuccess}
        onCancel={() => setEditingWarehouseId(null)}
      />
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Warehouse className="h-4 w-4 text-muted-foreground" />
            <h3 className="text-base font-semibold">Warehouses</h3>
            <Badge variant="outline">{total}</Badge>
          </div>
          <p className="text-sm text-muted-foreground">Inventory facilities and fulfillment locations.</p>
        </div>
        <PermissionGuard permission="org.warehouse.create">
          <Button onClick={() => setShowCreateForm(true)} className="w-full gap-2 sm:w-auto" size="sm">
            <Plus className="h-4 w-4" />
            Add Warehouse
          </Button>
        </PermissionGuard>
      </div>

      {warehouses.length === 0 ? (
        <Card className="p-8 text-center">
          <Warehouse className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <p className="mt-3 font-medium">No warehouses yet</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-muted-foreground">
            Add storage or fulfillment facilities to support inventory and operations.
          </p>
          <PermissionGuard permission="org.warehouse.create">
            <Button onClick={() => setShowCreateForm(true)} className="mt-4 gap-2" variant="outline">
              <Plus className="h-4 w-4" />
              Create Warehouse
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="overflow-hidden rounded-md border bg-background">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Code</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {warehouses.map((warehouse) => (
                <TableRow key={warehouse.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium leading-none">{warehouse.name}</p>
                      {warehouse.is_default && (
                        <Badge variant="outline" className="mt-2 text-xs">
                          Default
                        </Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>
                    <code className="rounded bg-muted px-2 py-1 text-xs">{warehouse.code}</code>
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">{getWarehouseTypeLabel(warehouse.type)}</Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-start gap-2 text-sm">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                      <div>
                        <p>{[warehouse.city, warehouse.state].filter(Boolean).join(", ") || "Not specified"}</p>
                        {warehouse.country && <p className="text-xs text-muted-foreground">{warehouse.country}</p>}
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant={warehouse.is_active ? "default" : "secondary"}>
                      {warehouse.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.warehouse.update">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setEditingWarehouseId(warehouse.id)}
                        aria-label={`Edit ${warehouse.name}`}
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                    </PermissionGuard>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

    </div>
  )
}
