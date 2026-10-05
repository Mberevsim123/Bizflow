"use client"

import { useMemo, useState } from "react"
import { format } from "date-fns"
import { Mail, MoreVertical, RotateCw, Search, ShieldCheck, Trash2, User, UserPlus } from "lucide-react"
import { useMembers, useRemoveMember, useUpdateMember } from "@/features/organization/hooks"
import { MEMBERSHIP_ROLES } from "@/features/organization/constants"
import { useRoles } from "@/features/access/hooks"
import { usePermissions } from "@/hooks/use-permissions"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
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
import type { MembershipWithUser } from "@/features/organization/types"

interface MembershipListProps {
  organizationId: string
  className?: string
}

export function MembershipList({ organizationId, className }: MembershipListProps) {
  const [showInviteForm, setShowInviteForm] = useState(false)
  const [removeTarget, setRemoveTarget] = useState<string | null>(null)
  const [roleTarget, setRoleTarget] = useState<MembershipWithUser | null>(null)
  const [nextRole, setNextRole] = useState<string>("")
  const [search, setSearch] = useState("")
  const [statusFilter, setStatusFilter] = useState<"all" | "active" | "inactive">("all")
  const [roleFilter, setRoleFilter] = useState("all")
  const { can } = usePermissions()
  const canReadRoles = can("access.role.read")

  const { data, isLoading, error, refetch } = useMembers(organizationId, 1, 100, true)
  const { data: rolesData } = useRoles(
    { include_system_roles: true, active_only: true, limit: 100 },
    { enabled: canReadRoles }
  )
  const removeMember = useRemoveMember()
  const updateMember = useUpdateMember()

  const members = useMemo(() => data?.items || [], [data?.items])
  const total = data?.total ?? members.length
  const roleOptions = rolesData?.items?.length
    ? rolesData.items.map((role) => ({ value: role.code, label: role.name }))
    : MEMBERSHIP_ROLES

  const filteredMembers = useMemo(() => {
    const query = search.trim().toLowerCase()
    return members.filter((member) => {
      const searchable = [
        member.user_full_name ?? "",
        member.user_email ?? "",
        member.role ?? "",
      ].join(" ").toLowerCase()
      const matchesSearch = !query || searchable.includes(query)
      const matchesStatus =
        statusFilter === "all" ||
        (statusFilter === "active" ? member.is_active : !member.is_active)
      const matchesRole = roleFilter === "all" || member.role === roleFilter
      return matchesSearch && matchesStatus && matchesRole
    })
  }, [members, roleFilter, search, statusFilter])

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
    const found = roleOptions.find((r) => r.value === role)
    return found?.label || role
  }

  const formatDate = (date?: string | null) => {
    if (!date) return "Not accepted"
    const parsed = new Date(date)
    return Number.isNaN(parsed.getTime()) ? "Not accepted" : format(parsed, "MMM yyyy")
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

  const openRoleDialog = (member: MembershipWithUser) => {
    setRoleTarget(member)
    setNextRole(member.role || "member")
  }

  const handleRoleChange = async () => {
    if (!roleTarget || !nextRole) return
    await updateMember.mutateAsync({
      organizationId,
      membershipId: roleTarget.id,
      data: { role: nextRole },
    })
    setRoleTarget(null)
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
            Invite Member
          </Button>
        </PermissionGuard>
      </div>

      <div className="flex flex-col gap-2 md:flex-row md:items-center">
        <div className="relative md:max-w-sm md:flex-1">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search members"
            className="pl-8"
          />
        </div>
        <Select value={roleFilter} onValueChange={setRoleFilter}>
          <SelectTrigger className="w-full md:w-52">
            <SelectValue placeholder="Role" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All roles</SelectItem>
            {roleOptions.map((role) => (
              <SelectItem key={role.value} value={role.value}>
                {role.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={statusFilter} onValueChange={(value) => setStatusFilter(value as typeof statusFilter)}>
          <SelectTrigger className="w-full md:w-44">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="active">Active</SelectItem>
            <SelectItem value="inactive">Inactive</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {filteredMembers.length === 0 ? (
        <Card className="p-8 text-center">
          <User className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <p className="mt-3 font-medium">No members found.</p>
          <p className="mx-auto mt-1 max-w-sm text-sm text-muted-foreground">
            Invite team members to collaborate inside this organization boundary.
          </p>
          <PermissionGuard permission="org.member.manage">
            <Button onClick={() => setShowInviteForm(true)} className="mt-4 gap-2" variant="outline">
              <UserPlus className="h-4 w-4" />
              Invite Member
            </Button>
          </PermissionGuard>
        </Card>
      ) : (
        <div className="overflow-hidden rounded-md border bg-background">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Member</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Joined</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredMembers.map((member) => (
                <TableRow key={member.id}>
                  <TableCell>
                    <div className="flex items-center gap-3">
                      <Avatar className="h-8 w-8">
                        <AvatarFallback>{getInitials(member.user_full_name)}</AvatarFallback>
                      </Avatar>
                      <div>
                        <p className="font-medium leading-none">{member.user_full_name || "Unknown User"}</p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {member.is_active ? "Can access this organization" : "Access suspended"}
                        </p>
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
                  <TableCell className="text-sm text-muted-foreground">
                    {formatDate(member.joined_at || member.accepted_at || member.created_at)}
                  </TableCell>
                  <TableCell className="text-right">
                    <PermissionGuard permission="org.member.manage">
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon" aria-label={`Actions for ${member.user_full_name || "member"}`}>
                            <MoreVertical className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuLabel>Actions</DropdownMenuLabel>
                          <DropdownMenuItem onClick={() => openRoleDialog(member)}>
                            Change role
                          </DropdownMenuItem>
                          <DropdownMenuSeparator />
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => setRemoveTarget(member.id)}
                          >
                            <Trash2 className="mr-2 h-4 w-4" />
                            Remove member
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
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

      <AlertDialog open={!!roleTarget} onOpenChange={(open) => !open && setRoleTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Change Member Role</AlertDialogTitle>
            <AlertDialogDescription>
              Select the role this member should use in the active organization.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <Select value={nextRole} onValueChange={setNextRole}>
            <SelectTrigger>
              <SelectValue placeholder="Select role" />
            </SelectTrigger>
            <SelectContent>
              {roleOptions.map((role) => (
                <SelectItem key={role.value} value={role.value}>
                  {role.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleRoleChange}>
              {updateMember.isPending ? "Updating..." : "Update Role"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
