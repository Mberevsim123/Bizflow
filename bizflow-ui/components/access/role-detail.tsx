"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import type { Route } from "next"
import { ArrowLeft, Edit, Trash2, Shield, Calendar, Clock } from "lucide-react"
import { format } from "date-fns"
import { useRole, useDeleteRole } from "@/features/access/hooks"
import { isSystemRole, canModifyRole, canDeleteRole } from "@/lib/permission-helpers"
import { PermissionGuard } from "./permission-guard"
import { ACCESS_PERMISSIONS } from "@/features/access/constants"
import { ROUTES } from "@/lib/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog"
import { cn } from "@/lib/utils"

interface RoleDetailProps {
  roleId: string
  className?: string
}

export function RoleDetail({ roleId, className }: RoleDetailProps) {
  const router = useRouter()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)

  const { data: role, isLoading, error } = useRole(roleId)
  const deleteRole = useDeleteRole()

  if (isLoading) {
    return (
      <div className={cn("space-y-6", className)}>
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (error || !role) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load role</p>
        <Button variant="outline" onClick={() => router.push(`${ROUTES.ACCESS}/roles` as Route)} className="mt-4">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
      </Card>
    )
  }

  const isSystem = isSystemRole(role)
  const canEdit = canModifyRole(role)
  const canDelete = canDeleteRole(role)

  const handleDelete = async () => {
    await deleteRole.mutateAsync(role.id)
    router.push(`${ROUTES.ACCESS}/roles` as Route)
  }

  return (
    <div className={cn("space-y-6", className)}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => router.push(`${ROUTES.ACCESS}/roles` as Route)}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">{role.name}</h1>
            <div className="flex items-center gap-2 text-sm">
              <code className="text-xs bg-muted px-2 py-1 rounded">{role.code}</code>
              <Badge variant={isSystem ? "default" : "secondary"}>
                {isSystem ? "System" : "Organization"}
              </Badge>
              <Badge variant={role.is_active ? "success" : "destructive"}>
                {role.is_active ? "Active" : "Inactive"}
              </Badge>
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_UPDATE}>
            <Button onClick={() => router.push(`${ROUTES.ACCESS}/roles/${role.id}/edit` as Route)} disabled={!canEdit}>
              <Edit className="h-4 w-4 mr-2" />
              Edit
            </Button>
          </PermissionGuard>
          <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_DELETE}>
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)} disabled={!canDelete}>
              <Trash2 className="h-4 w-4 mr-2" />
              Delete
            </Button>
          </PermissionGuard>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Role Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {role.description && (
            <div>
              <p className="text-sm text-muted-foreground">Description</p>
              <p className="mt-1">{role.description}</p>
            </div>
          )}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex items-center gap-2 text-sm">
              <Shield className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Type:</span>
              <span>{isSystem ? "System" : "Organization"}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Calendar className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Created:</span>
              <span>{format(new Date(role.created_at), "MMM d, yyyy")}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Clock className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Updated:</span>
              <span>{format(new Date(role.updated_at), "MMM d, yyyy")}</span>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Permissions</CardTitle>
          <CardDescription>{role.permissions?.length || 0} permissions assigned</CardDescription>
        </CardHeader>
        <CardContent>
          {role.permissions && role.permissions.length > 0 ? (
            <div className="space-y-2">
              {role.permissions.map((p) => (
                <div key={p.id} className="flex items-center gap-3 rounded-md border p-3">
                  <code className="text-sm font-mono">{p.code}</code>
                  {p.description && <span className="text-sm text-muted-foreground">{p.description}</span>}
                  <Badge variant="outline" className="ml-auto">
                    {p.module}.{p.resource}
                  </Badge>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-8 text-center text-muted-foreground">No permissions assigned</div>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Role</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete &quot;{role.name}&quot;? This cannot be undone.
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
