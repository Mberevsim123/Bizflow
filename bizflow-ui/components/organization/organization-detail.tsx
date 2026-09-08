"use client"

import { useEffect, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { ArrowLeft, Edit, Trash2, Building2, Users, Warehouse, GitBranch, Calendar, Clock, ShieldAlert } from "lucide-react"
import { format } from "date-fns"
import { useOrganization, useDeleteOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { PermissionGuard } from "@/components/access/permission-guard"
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

  const stats = [
    { label: "Members", value: (org as OrganizationDetailType).memberships?.length || 0, icon: Users },
    { label: "Branches", value: (org as OrganizationDetailType).branches?.length || 0, icon: GitBranch },
    { label: "Warehouses", value: (org as OrganizationDetailType).warehouses?.length || 0, icon: Warehouse },
    { label: "Plan", value: org.subscription_plan || "Free", icon: Building2 },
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
  const requestedTab = searchParams.get("tab")
  const activeTab =
    requestedTab === "branches" || requestedTab === "warehouses" || requestedTab === "members"
      ? requestedTab
      : "members"

  return (
    <div className={cn("space-y-6", className)}>
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" size="icon" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold">{org.name}</h1>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-muted-foreground">{org.slug}</span>
              {org.status && (
                <Badge className={STATUS_COLORS[org.status.toLowerCase()] || STATUS_COLORS.active}>
                  {org.status}
                </Badge>
              )}
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <PermissionGuard permission="org.organization.update">
            <Button onClick={() => router.push(ORGANIZATION_ROUTES.EDIT(org.id))}>
              <Edit className="mr-2 h-4 w-4" />
              Edit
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

      {/* Description */}
      {(org.description || createdAtFormatted || updatedAtFormatted) && (
        <Card>
          <CardHeader>
            <CardTitle>About</CardTitle>
          </CardHeader>
          <CardContent>
            {org.description && <p className="text-muted-foreground">{org.description}</p>}
            <div className="mt-4 flex flex-wrap gap-4 text-sm text-muted-foreground">
              {createdAtFormatted && (
                <span className="flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  Created {createdAtFormatted}
                </span>
              )}
              {updatedAtFormatted && (
                <span className="flex items-center gap-1">
                  <Clock className="h-4 w-4" />
                  Updated {updatedAtFormatted}
                </span>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tabs or Direct Lists */}
      {showTabs ? (
        <Tabs defaultValue={activeTab} className="space-y-4">
          <TabsList>
            <TabsTrigger value="members">Members</TabsTrigger>
            <TabsTrigger value="branches">Branches</TabsTrigger>
            <TabsTrigger value="warehouses">Warehouses</TabsTrigger>
          </TabsList>

          <TabsContent value="members">
            <MembershipList organizationId={org.id} />
          </TabsContent>

          <TabsContent value="branches">
            <BranchList organizationId={org.id} />
          </TabsContent>

          <TabsContent value="warehouses">
            <WarehouseList organizationId={org.id} />
          </TabsContent>
        </Tabs>
      ) : (
        <div className="space-y-6">
          <MembershipList organizationId={org.id} />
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
