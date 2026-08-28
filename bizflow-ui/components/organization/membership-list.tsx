"use client"

import { useState } from "react"
import { UserPlus, User, Mail, Trash2 } from "lucide-react"
import { useMembers, useRemoveMember } from "@/features/organization/hooks"
import { MEMBERSHIP_ROLES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Skeleton } from "@/components/ui/skeleton"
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
import { cn } from "@/lib/utils"
import { MembershipInvite } from "./membership-invite"

interface MembershipListProps {
  organizationId: string
  className?: string
}

export function MembershipList({ organizationId, className }: MembershipListProps) {
  const [showInviteForm, setShowInviteForm] = useState(false)
  const [removeTarget, setRemoveTarget] = useState<string | null>(null)

  const { data, isLoading, error, refetch } = useMembers(organizationId)
  const removeMember = useRemoveMember()

  const members = data?.items || []

  const getInitials = (name?: string | null) => {
    if (!name) return "U"
    return name
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2)
  }

  const getRoleLabel = (role?: string | null) => {
    if (!role) return "Unknown"
    const found = MEMBERSHIP_ROLES.find((r) => r.value === role)
    return found?.label || role
  }

  const handleRemove = async () => {
    if (!removeTarget) return
    await removeMember.mutateAsync({
      organizationId,
      membershipId: removeTarget,
    })
    setRemoveTarget(null)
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
        <p className="text-destructive">Failed to load members</p>
      </Card>
    )
  }

  if (showInviteForm) {
    return (
      <MembershipInvite
        organizationId={organizationId}
        onSuccess={() => {
          setShowInviteForm(false)
          refetch()
        }}
        onCancel={() => setShowInviteForm(false)}
      />
    )
  }

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Members</h3>
          <p className="text-sm text-muted-foreground">Manage organization members</p>
        </div>
        <PermissionGuard permission="org.member.manage">
          <Button onClick={() => setShowInviteForm(true)} className="gap-2" size="sm">
            <UserPlus className="h-4 w-4" />
            Add Member
          </Button>
        </PermissionGuard>
      </div>

      {members.length === 0 ? (
        <Card className="p-8 text-center">
          <User className="mx-auto h-12 w-12 text-muted-foreground/50" />
          <p className="mt-4 text-muted-foreground">No members found</p>
          <PermissionGuard permission="org.member.manage">
            <Button onClick={() => setShowInviteForm(true)} className="mt-4 gap-2" variant="outline">
              <UserPlus className="h-4 w-4" />
              Add Member
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>User</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {members.map((member) => (
                <TableRow key={member.id}>
                  <TableCell>
                    <div className="flex items-center gap-3">
                      <Avatar className="h-8 w-8">
                        <AvatarFallback>{getInitials(member.user_full_name)}</AvatarFallback>
                      </Avatar>
                      <div>
                        <p className="font-medium">{member.user_full_name || "Unknown User"}</p>
                        <p className="text-xs text-muted-foreground">{member.user_id.slice(0, 8)}...</p>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    {member.user_email && (
                      <div className="flex items-center gap-1 text-sm">
                        <Mail className="h-3 w-3 text-muted-foreground" />
                        <span>{member.user_email}</span>
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">{getRoleLabel(member.role)}</Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={member.is_active ? "default" : "secondary"}>
                      {member.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.member.manage">
                      <Button
                        variant="ghost"
                        size="icon"
                        className="text-destructive hover:text-destructive"
                        onClick={() => setRemoveTarget(member.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </PermissionGuard>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <AlertDialog open={!!removeTarget} onOpenChange={(open) => !open && setRemoveTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Member</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to remove this member? They will lose access to this organization.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleRemove} className="bg-destructive">
              {removeMember.isPending ? "Removing..." : "Remove"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}