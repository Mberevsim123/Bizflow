"use client"

import { useState } from "react"
import { User, XCircle } from "lucide-react"
import { format } from "date-fns"
import { useRole, useRevokeAssignment } from "@/features/access/hooks"
import { PermissionGuard } from "./permission-guard"
import { ACCESS_PERMISSIONS, getScopeTypeLabel } from "@/features/access/constants"
import { Button } from "@/components/ui/button"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog"
import { cn } from "@/lib/utils"
import type { RoleAssignment, RoleDetail } from "@/features/access/types"

interface RoleAssignmentListProps {
  roleId: string
  className?: string
}

export function RoleAssignmentList({ roleId, className }: RoleAssignmentListProps) {
  const [revokeTarget, setRevokeTarget] = useState<string | null>(null)

  const { data: role, isLoading, refetch } = useRole(roleId)
  const revokeAssignment = useRevokeAssignment()

  const assignments =
    (role as (RoleDetail & { assignments?: RoleAssignment[] }) | undefined)
      ?.assignments || []

  const handleRevoke = async () => {
    if (!revokeTarget) return
    await revokeAssignment.mutateAsync(revokeTarget)
    setRevokeTarget(null)
    refetch()
  }

  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    )
  }

  if (assignments.length === 0) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        <User className="h-12 w-12 mx-auto text-muted-foreground/50" />
        <p className="mt-4">No users assigned to this role</p>
      </div>
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>User</TableHead>
              <TableHead>Scope</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Expires</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {assignments.map((assignment) => (
              <TableRow key={assignment.id}>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <User className="h-4 w-4 text-muted-foreground" />
                    <span className="font-mono text-sm">
                      {assignment.user_id.slice(0, 8)}...
                    </span>
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant="outline">
                    {getScopeTypeLabel(assignment.scope_type)}
                  </Badge>
                  {assignment.scope_id && (
                    <span className="text-xs text-muted-foreground ml-2">
                      {assignment.scope_id.slice(0, 8)}...
                    </span>
                  )}
                </TableCell>
                <TableCell>
                  <Badge
                    variant={assignment.is_effective ? "success" : "secondary"}
                    className={cn(
                      assignment.is_effective
                        ? "bg-green-500/10 text-green-700"
                        : "bg-gray-500/10 text-gray-700"
                    )}
                  >
                    {assignment.is_effective ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  {assignment.expires_at ? (
                    <span className="text-sm">
                      {format(new Date(assignment.expires_at), "MMM d, yyyy")}
                    </span>
                  ) : (
                    <span className="text-sm text-muted-foreground">Never</span>
                  )}
                </TableCell>
                <TableCell className="text-right">
                  <PermissionGuard permission={ACCESS_PERMISSIONS.ROLE_ASSIGN}>
                    {assignment.is_effective && (
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-destructive hover:text-destructive"
                        onClick={() => setRevokeTarget(assignment.id)}
                      >
                        <XCircle className="h-4 w-4 mr-1" />
                        Revoke
                      </Button>
                    )}
                  </PermissionGuard>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <AlertDialog open={!!revokeTarget} onOpenChange={(open) => !open && setRevokeTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Revoke Assignment</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to revoke this role assignment? The user will lose these permissions.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleRevoke} className="bg-destructive">
              {revokeAssignment.isPending ? "Revoking..." : "Revoke"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
