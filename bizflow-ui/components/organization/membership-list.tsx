"use client"

import { useState } from "react"
import { Mail, RotateCw, ShieldCheck, Trash2, User, UserPlus } from "lucide-react"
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
  const total = data?.total ?? members.length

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
      <Card className={cn("p-8 text-center", className)}>
        <User className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium text-destructive">Failed to load members</p>
        <Button variant="outline" size="sm" onClick={() => refetch()} className="mt-4 gap-2">
          <RotateCw className="h-4 w-4" />
          Retry
        </Button>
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
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-muted-foreground" />
            <h3 className="text-base font-semibold">Members</h3>
            <Badge variant="outline">{total}</Badge>
          </div>
          <p className="text-sm text-muted-foreground">Tenant users and their organization roles.</p>
        </div>
        <PermissionGuard permission="org.member.manage">
          <Button onClick={() => setShowInviteForm(true)} className="w-full gap-2 sm:w-auto" size="sm">
            <UserPlus className="h-4 w-4" />
            Add Member
          </Button>
        </PermissionGuard>
      </div>

      {members.length === 0 ? (
        <Card className="p-8 text-center">
          <User className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <p className="mt-3 font-medium">No members yet</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-muted-foreground">
            Add trusted users to operate inside this organization boundary.
          </p>
          <PermissionGuard permission="org.member.manage">
            <Button onClick={() => setShowInviteForm(true)} className="mt-4 gap-2" variant="outline">
              <UserPlus className="h-4 w-4" />
              Add Member
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="overflow-hidden rounded-md border bg-background">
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
                        <p className="font-medium leading-none">{member.user_full_name || "Unknown User"}</p>
                        <p className="text-xs text-muted-foreground">{member.user_id.slice(0, 8)}...</p>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    {member.user_email ? (
                      <div className="flex items-center gap-1 text-sm">
                        <Mail className="h-3 w-3 text-muted-foreground" />
                        <span>{member.user_email}</span>
                      </div>
                    ) : (
                      <span className="text-sm text-muted-foreground">Not available</span>
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline" className="gap-1">
                      <ShieldCheck className="h-3 w-3" />
                      {getRoleLabel(member.role)}
                    </Badge>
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
                        aria-label={`Remove ${member.user_full_name || member.user_id}`}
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
