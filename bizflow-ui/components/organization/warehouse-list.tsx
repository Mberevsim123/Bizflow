"use client"

import { useState } from "react"
import { Plus, Edit, Warehouse } from "lucide-react"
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
      <Card className="p-8 text-center">
        <p className="text-destructive">Failed to load warehouses</p>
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
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Warehouses</h3>
          <p className="text-sm text-muted-foreground">Manage your organization warehouses</p>
        </div>
        <PermissionGuard permission="org.warehouse.create">
          <Button onClick={() => setShowCreateForm(true)} className="gap-2" size="sm">
            <Plus className="h-4 w-4" />
            Add Warehouse
          </Button>
        </PermissionGuard>
      </div>

      {warehouses.length === 0 ? (
        <Card className="p-8 text-center">
          <Warehouse className="mx-auto h-12 w-12 text-muted-foreground/50" />
          <p className="mt-4 text-muted-foreground">No warehouses found</p>
          <PermissionGuard permission="org.warehouse.create">
            <Button onClick={() => setShowCreateForm(true)} className="mt-4 gap-2" variant="outline">
              <Plus className="h-4 w-4" />
              Create Warehouse
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead>Code</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {warehouses.map((warehouse) => (
                <TableRow key={warehouse.id}>
                  <TableCell>
                    <div>
                      <p className="font-medium">{warehouse.name}</p>
                      {warehouse.is_default && (
                        <Badge variant="outline" className="text-xs">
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
                    <Badge variant={warehouse.is_active ? "default" : "secondary"}>
                      {warehouse.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.warehouse.update">
                      <Button variant="ghost" size="icon" onClick={() => setEditingWarehouseId(warehouse.id)}>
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