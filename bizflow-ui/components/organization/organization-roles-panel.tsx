"use client"

import { useMemo, useState } from "react"
import Link from "next/link"
import { MoreVertical, Plus, RotateCw, Search, Shield, ShieldCheck, Trash2 } from "lucide-react"
import { useDeleteRole, useRoles } from "@/features/access/hooks"
import { ACCESS_PERMISSIONS } from "@/features/access/constants"
import { canDeleteRole, isSystemRole } from "@/lib/permission-helpers"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { cn } from "@/lib/utils"
import type { Role } from "@/features/access/types"

interface OrganizationRolesPanelProps {
  className?: string
}

export function OrganizationRolesPanel({ className }: OrganizationRolesPanelProps) {
  const [search, setSearch] = useState("")
  const [deleteTarget, setDeleteTarget] = useState<Role | null>(null)
  const { data, isLoading, error, refetch } = useRoles({
    include_system_roles: true,
    active_only: false,
    limit: 100,
  })
  const deleteRole = useDeleteRole()
  const roles = useMemo(() => data?.items ?? [], [data?.items])

  const filteredRoles = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return roles
    return roles.filter((role) =>
      [role.name, role.code, role.description ?? ""].some((value) =>
        value.toLowerCase().includes(query)
      )
    )
  }, [roles, search])

  const handleDelete = async () => {
    if (!deleteTarget) return
    await deleteRole.mutateAsync(deleteTarget.id)
    setDeleteTarget(null)
  }

  if (isLoading) {
    return (
      <div className={cn("space-y-3", className)}>
        <Skeleton className="h-10 w-72" />
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-14 w-full" />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <Shield className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium text-destructive">Unable to load organization roles.</p>
        <Button variant="outline" size="sm" onClick={() => refetch()} className="mt-4 gap-2">
          <RotateCw className="h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-muted-foreground" />
            <h3 className="text-base font-semibold">Roles & Permissions</h3>
            <Badge variant="outline">{roles.length}</Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            Tenant-scoped roles available for this active organization.
          </p>
        </div>
        <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_CREATE}>
          <Button asChild size="sm" className="gap-2">
            <Link href="/access/roles/create">
              <Plus className="h-4 w-4" />
              Create Role
            </Link>
          </Button>
        </PermissionGuard>
      </div>

      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search roles"
          className="pl-8"
        />
      </div>

      {filteredRoles.length === 0 ? (
        <Card className="p-8 text-center">
          <Shield className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <p className="mt-3 font-medium">
            {search ? "No roles match your search." : "No custom roles found."}
          </p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-muted-foreground">
            Create a role to define organization-specific access.
          </p>
        </Card>
      ) : (
        <div className="overflow-hidden rounded-md border bg-background">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Role</TableHead>
                <TableHead>Permissions</TableHead>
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
                      <p className="font-medium leading-none">{role.name}</p>
                      {role.description && (
                        <p className="mt-1 max-w-md truncate text-xs text-muted-foreground">
                          {role.description}
                        </p>
                      )}
                    </div>
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {isSystemRole(role) ? "Managed by BizFlow" : "Custom permission set"}
                  </TableCell>
                  <TableCell>
                    <Badge variant={isSystemRole(role) ? "default" : "secondary"}>
                      {isSystemRole(role) ? "System" : "Custom"}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={role.is_active ? "default" : "secondary"}>
                      {role.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" aria-label={`Actions for ${role.name}`}>
                          <MoreVertical className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuLabel>Actions</DropdownMenuLabel>
                        <DropdownMenuItem asChild>
                          <Link href={`/access/roles/${role.id}`}>View details</Link>
                        </DropdownMenuItem>
                        <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_UPDATE}>
                          <DropdownMenuItem asChild disabled={isSystemRole(role)}>
                            <Link href={`/access/roles/${role.id}/edit`}>Edit role</Link>
                          </DropdownMenuItem>
                        </PermissionGuard>
                        <DropdownMenuSeparator />
                        <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_DELETE}>
                          <DropdownMenuItem
                            disabled={!canDeleteRole(role)}
                            className="text-destructive"
                            onClick={() => setDeleteTarget(role)}
                          >
                            <Trash2 className="mr-2 h-4 w-4" />
                            Delete custom role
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

      <AlertDialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Role</AlertDialogTitle>
            <AlertDialogDescription>
              Delete &quot;{deleteTarget?.name}&quot;? Managed roles cannot be deleted and the backend remains authoritative.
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
