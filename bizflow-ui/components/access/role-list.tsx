"use client"

import { useState, useMemo } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { Plus, Search, MoreVertical, Edit, Trash2, Eye } from "lucide-react"
import { useRoles, useDeleteRole } from "@/features/access/hooks"
import { isSystemRole, canModifyRole, canDeleteRole } from "@/lib/permission-helpers"
import { PermissionGuard } from "./permission-guard"
import { ACCESS_PERMISSIONS } from "@/features/access/constants"
import { ROUTES } from "@/lib/constants"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog"
import { cn } from "@/lib/utils"
import type { Role } from "@/features/access/types"

interface RoleListProps {
  className?: string
}

export function RoleList({ className }: RoleListProps) {
  const router = useRouter()
  const [searchQuery, setSearchQuery] = useState("")
  const [deleteTarget, setDeleteTarget] = useState<Role | null>(null)

  const { data, isLoading, error } = useRoles({ include_system_roles: true, active_only: true })
  const deleteRole = useDeleteRole()

  const filteredRoles = useMemo(() => {
    const roles = data?.items || []
    let result = roles
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase().trim()
      result = result.filter(
        (r) =>
          r.name.toLowerCase().includes(query) ||
          r.code.toLowerCase().includes(query) ||
          r.description?.toLowerCase().includes(query)
      )
    }
    return result
  }, [data?.items, searchQuery])

  const handleDelete = async () => {
    if (!deleteTarget) return
    await deleteRole.mutateAsync(deleteTarget.id)
    setDeleteTarget(null)
  }

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load roles</p>
      </Card>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search roles..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8"
          />
        </div>
        <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_CREATE}>
          <Button onClick={() => router.push(`${ROUTES.ACCESS}/roles/create` as Route)} className="gap-2">
            <Plus className="h-4 w-4" />
            Create Role
          </Button>
        </PermissionGuard>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Roles</CardTitle>
          <CardDescription>Manage organization roles and permissions</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : filteredRoles.length === 0 ? (
            <div className="py-8 text-center text-muted-foreground">
              {searchQuery ? "No roles match your search" : "No roles available"}
            </div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Role</TableHead>
                    <TableHead>Code</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredRoles.map((role) => (
                    <TableRow key={role.id}>
                      <TableCell>
                        <div>
                          <p className="font-medium">{role.name}</p>
                          {role.description && (
                            <p className="text-sm text-muted-foreground truncate max-w-xs">
                              {role.description}
                            </p>
                          )}
                        </div>
                      </TableCell>
                      <TableCell>
                        <code className="text-xs bg-muted px-2 py-1 rounded">{role.code}</code>
                      </TableCell>
                      <TableCell>
                        <Badge variant={isSystemRole(role) ? "default" : "secondary"}>
                          {isSystemRole(role) ? "System" : "Organization"}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant={role.is_active ? "success" : "destructive"}>
                          {role.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreVertical className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuLabel>Actions</DropdownMenuLabel>
                            <DropdownMenuItem onClick={() => router.push(`${ROUTES.ACCESS}/roles/${role.id}` as Route)}>
                              <Eye className="h-4 w-4 mr-2" />
                              View Details
                            </DropdownMenuItem>
                            <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_UPDATE}>
                              <DropdownMenuItem
                                onClick={() => router.push(`${ROUTES.ACCESS}/roles/${role.id}/edit` as Route)}
                                disabled={!canModifyRole(role)}
                              >
                                <Edit className="h-4 w-4 mr-2" />
                                Edit
                              </DropdownMenuItem>
                            </PermissionGuard>
                            <DropdownMenuSeparator />
                            <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_DELETE}>
                              <DropdownMenuItem
                                onClick={() => setDeleteTarget(role)}
                                disabled={!canDeleteRole(role)}
                                className="text-destructive"
                              >
                                <Trash2 className="h-4 w-4 mr-2" />
                                Delete
                              </DropdownMenuItem>
                            </PermissionGuard>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Role</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete the role &quot;{deleteTarget?.name}&quot;? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive">
              {deleteRole.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
