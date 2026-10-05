"use client"

import { useEffect, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { ArrowLeft, Edit, Trash2, Building2, Users, Warehouse, GitBranch, ShieldAlert, ShieldCheck, Settings } from "lucide-react"
import { format } from "date-fns"
import { useOrganization, useDeleteOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
import { usePermissions } from "@/hooks/use-permissions"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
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
import { useOrganizationStore } from "@/stores"
import { BranchList } from "./branch-list"
import { WarehouseList } from "./warehouse-list"
import { MembershipList } from "./membership-list"
import { OrganizationRolesPanel } from "./organization-roles-panel"
import type { OrganizationDetail as OrganizationDetailType } from "@/features/organization/types"

interface OrganizationDetailProps {
  organizationId: string
  className?: string
  showTabs?: boolean
}

const STATUS_COLORS: Record<string, string> = {
  active: "bg-green-500/10 text-green-700 border-green-200",
  inactive: "bg-gray-500/10 text-gray-700 border-gray-200",
  suspended: "bg-yellow-500/10 text-yellow-700 border-yellow-200",
  trial: "bg-blue-500/10 text-blue-700 border-blue-200",
  cancelled: "bg-red-500/10 text-red-700 border-red-200",
}

function getHttpStatus(error: unknown): number | undefined {
  if (typeof error !== "object" || error === null) return undefined
  const response = "response" in error ? (error as { response?: { status?: number } }).response : undefined
  return response?.status
}

function getParsedErrorMessage(error: unknown): string | undefined {
  if (typeof error !== "object" || error === null) return undefined
  const parsedError = "parsedError" in error ? (error as { parsedError?: { message?: string } }).parsedError : undefined
  if (parsedError?.message) return parsedError.message
  const response = "response" in error ? (error as { response?: { data?: { message?: string; detail?: string } } }).response : undefined
  return response?.data?.message || response?.data?.detail
}

export function OrganizationDetail({ organizationId, className, showTabs = true }: OrganizationDetailProps) {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const setCurrentOrganization = useOrganizationStore((state) => state.setCurrentOrganization)
  const { can } = usePermissions()

  const { data: org, isLoading, error } = useOrganization(organizationId)
  const deleteOrg = useDeleteOrganization()

  useEffect(() => {
    if (org?.id) {
      setCurrentOrganization(org)
    }
  }, [org, setCurrentOrganization])

  if (isLoading) {
    return (
      <div className={cn("space-y-6", className)}>
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  // Handle 403 Forbidden or general errors cleanly
  if (error || !org || !org.id) {
    const isForbidden = getHttpStatus(error) === 403
    const errorMessage =
      getParsedErrorMessage(error) ||
      (isForbidden ? "You don't have permission to access this organization." : error?.message || "Organization not found")

    return (
      <Card className={cn("p-8 text-center", className)}>
        {isForbidden ? (
          <ShieldAlert className="mx-auto h-12 w-12 text-yellow-500/80" />
        ) : (
          <Building2 className="mx-auto h-12 w-12 text-muted-foreground/50" />
        )}
        <p className="mt-4 font-semibold text-destructive">
          {isForbidden ? "Access Denied" : "Failed to load organization"}
        </p>
        <p className="mt-1 text-sm text-muted-foreground">{errorMessage}</p>
        <Button variant="outline" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)} className="mt-4">
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Organizations
        </Button>
      </Card>
    )
  }

  const handleDelete = async () => {
    await deleteOrg.mutateAsync(org.id)
    router.push(ORGANIZATION_ROUTES.LIST)
  }

  const memberCount = (org as OrganizationDetailType).memberships?.length || 0
  const branchCount = (org as OrganizationDetailType).branches?.length || 0
  const warehouseCount = (org as OrganizationDetailType).warehouses?.length || 0
  const activeMembers = (org as OrganizationDetailType).memberships?.filter((member) => member.is_active).length || 0
  const inactiveMembers = Math.max(memberCount - activeMembers, 0)

  const stats = [
    { label: "Members", value: memberCount, icon: Users },
    { label: "Branches", value: branchCount, icon: GitBranch },
    { label: "Warehouses", value: warehouseCount, icon: Warehouse },
    { label: "Security", value: `${activeMembers}/${memberCount}`, icon: ShieldCheck },
  ]

  const formatDateSafely = (dateString?: string) => {
    if (!dateString) return null
    try {
      const parsedDate = new Date(dateString)
      return isNaN(parsedDate.getTime()) ? null : format(parsedDate, "MMM d, yyyy")
    } catch {
      return null
    }
  }

  const createdAtFormatted = formatDateSafely(org.created_at)
  const updatedAtFormatted = formatDateSafely(org.updated_at)
  const availableTabs = [
    { value: "overview", label: "Overview" },
    { value: "members", label: "Members" },
    { value: "roles", label: "Roles & Permissions" },
    { value: "branches", label: "Branches" },
    { value: "warehouses", label: "Warehouses" },
    { value: "security", label: "Security" },
    { value: "settings", label: "Settings" },
  ]
  const requestedTab = searchParams.get("tab")
  const activeTab = availableTabs.some((tab) => tab.value === requestedTab)
    ? requestedTab!
    : availableTabs[0]?.value || "overview"
  const handleTabChange = (value: string) => {
    router.replace(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=${value}`)
  }

  return (
    <div className={cn("space-y-6", className)}>
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">{org.name}</h1>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="text-muted-foreground">{org.slug}</span>
              {org.status && (
                <Badge className={STATUS_COLORS[org.status.toLowerCase()] || STATUS_COLORS.active}>
                  {org.status}
                </Badge>
              )}
              <span className="text-muted-foreground">{memberCount} Members</span>
              <span className="text-muted-foreground">{branchCount} Branches</span>
              <span className="text-muted-foreground">{warehouseCount} Warehouses</span>
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="org.member.manage">
            <Button variant="outline" onClick={() => router.push(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=members`)}>
              <Users className="mr-2 h-4 w-4" />
              Invite Member
            </Button>
          </PermissionGuard>
          <PermissionGuard permission="org.organization.update">
            <Button onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(org.id))}>
              <Edit className="mr-2 h-4 w-4" />
              Edit Organization
            </Button>
          </PermissionGuard>
          <PermissionGuard permission="org.organization.delete">
            <Button variant="destructive" onClick={() => setShowDeleteDialog(true)}>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </Button>
          </PermissionGuard>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <Card key={stat.label}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">{stat.label}</CardTitle>
                <Icon className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold capitalize">{stat.value}</div>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Tabs or Direct Lists */}
      {showTabs ? (
        <Tabs value={activeTab} onValueChange={handleTabChange} className="space-y-4">
          <TabsList className="flex h-auto flex-wrap justify-start">
            {availableTabs.map((tab) => (
              <TabsTrigger key={tab.value} value={tab.value}>
                {tab.label}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value="overview">
            <div className="space-y-4">
            <div className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
              <Card>
                <CardHeader>
                  <CardTitle>Overview</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {org.description ? (
                    <p className="text-sm leading-6 text-muted-foreground">{org.description}</p>
                  ) : (
                    <p className="text-sm text-muted-foreground">No organization description has been added.</p>
                  )}
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-md border p-3">
                      <p className="text-xs text-muted-foreground">Slug</p>
                      <p className="mt-1 font-medium">{org.slug}</p>
                    </div>
                    <div className="rounded-md border p-3">
                      <p className="text-xs text-muted-foreground">Status</p>
                      <p className="mt-1 font-medium capitalize">{org.status}</p>
                    </div>
                    <div className="rounded-md border p-3">
                      <p className="text-xs text-muted-foreground">Created</p>
                      <p className="mt-1 font-medium">{createdAtFormatted || "Unknown"}</p>
                    </div>
                    <div className="rounded-md border p-3">
                      <p className="text-xs text-muted-foreground">Updated</p>
                      <p className="mt-1 font-medium">{updatedAtFormatted || "Unknown"}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>Operational Context</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Active members</span>
                    <span className="font-medium">{activeMembers}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Inactive members</span>
                    <span className="font-medium">{inactiveMembers}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Branches</span>
                    <span className="font-medium">{branchCount}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Warehouses</span>
                    <span className="font-medium">{warehouseCount}</span>
                  </div>
                </CardContent>
              </Card>
            </div>
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              <Card className="transition-colors hover:bg-accent/40">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Users className="h-4 w-4 text-muted-foreground" />
                    Members
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-muted-foreground">Invite users, review status, and change organization roles.</p>
                  <Button variant="outline" size="sm" onClick={() => router.push(`${ORGANIZATION_ROUTES.DETAIL(org.id)}?tab=members`)}>
                    Open members
                  </Button>
                </CardContent>
              </Card>
              <Card className="transition-colors hover:bg-accent/40">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <ShieldCheck className="h-4 w-4 text-muted-foreground" />
                    Roles & Permissions
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-muted-foreground">View tenant roles and manage custom permission sets.</p>
                  <Button variant="outline" size="sm" onClick={() => router.push(ORGANIZATION_ROUTES.ROLES(org.id))}>
                    Open roles
                  </Button>
                </CardContent>
              </Card>
              <Card className="transition-colors hover:bg-accent/40">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <GitBranch className="h-4 w-4 text-muted-foreground" />
                    Branches
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-muted-foreground">Manage offices, shops, headquarters, and operating locations.</p>
                  <Button variant="outline" size="sm" onClick={() => router.push(ORGANIZATION_ROUTES.BRANCHES(org.id))}>
                    Open branches
                  </Button>
                </CardContent>
              </Card>
              <Card className="transition-colors hover:bg-accent/40">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Warehouse className="h-4 w-4 text-muted-foreground" />
                    Warehouses
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-muted-foreground">Maintain storage and fulfillment facilities for operations.</p>
                  <Button variant="outline" size="sm" onClick={() => router.push(ORGANIZATION_ROUTES.WAREHOUSES(org.id))}>
                    Open warehouses
                  </Button>
                </CardContent>
              </Card>
            </div>
            </div>
          </TabsContent>

          <TabsContent value="members">
            <MembershipList organizationId={org.id} />
          </TabsContent>

          <TabsContent value="roles">
            <OrganizationRolesPanel />
          </TabsContent>

          <TabsContent value="branches">
            <BranchList organizationId={org.id} />
          </TabsContent>

          <TabsContent value="warehouses">
            <WarehouseList organizationId={org.id} />
          </TabsContent>

          <TabsContent value="security">
            <Card>
              <CardHeader>
                <CardTitle>Security</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">Active members</p>
                  <p className="mt-2 text-2xl font-semibold">{activeMembers}</p>
                </div>
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">Suspended members</p>
                  <p className="mt-2 text-2xl font-semibold">{inactiveMembers}</p>
                </div>
                <div className="rounded-md border p-4">
                  <p className="text-sm text-muted-foreground">Role administration</p>
                  <p className="mt-2 text-sm font-medium">
                    {can("access.role.read") ? "Available in this tenant" : "Restricted"}
                  </p>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="settings">
            <Card>
              <CardHeader>
                <CardTitle>Settings</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-md border p-3">
                    <p className="text-xs text-muted-foreground">Name</p>
                    <p className="mt-1 font-medium">{org.name}</p>
                  </div>
                  <div className="rounded-md border p-3">
                    <p className="text-xs text-muted-foreground">Status</p>
                    <p className="mt-1 font-medium capitalize">{org.status}</p>
                  </div>
                </div>
                <PermissionGuard permission="org.organization.update">
                  <Button onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(org.id))}>
                    <Settings className="mr-2 h-4 w-4" />
                    Edit settings
                  </Button>
                </PermissionGuard>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      ) : (
        <div className="space-y-6">
          <MembershipList organizationId={org.id} />
          <OrganizationRolesPanel />
          <BranchList organizationId={org.id} />
          <WarehouseList organizationId={org.id} />
        </div>
      )}

      {/* Delete Dialog */}
      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Organization</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete &quot;{org.name}&quot;? This action cannot be undone.
              All data associated with this organization will be permanently removed.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive">
              {deleteOrg.isPending ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
