"use client"

import { useEffect, useMemo } from "react"
import { useRouter } from "next/navigation"
import { useQueryClient } from "@tanstack/react-query"
import { ArrowRight, Building2, LockKeyhole, Plus, RefreshCw } from "lucide-react"
import { useOrganizations } from "@/features/organization/hooks"
import { useAuthStore, useOrganizationStore, usePermissionStore } from "@/stores"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

interface OrganizationListProps {
  className?: string
}

function getHttpStatus(error: unknown): number | undefined {
  if (typeof error !== "object" || error === null) return undefined
  return "response" in error
    ? (error as { response?: { status?: number } }).response?.status
    : undefined
}

export function OrganizationList({ className }: OrganizationListProps) {
  const router = useRouter()
  const queryClient = useQueryClient()
  const { data, isLoading, error } = useOrganizations()
  const { currentOrganization, setCurrentOrganization, setOrganizations, setFirstTimeUser } = useOrganizationStore()
  const clearAuthPermissions = useAuthStore((state) => state.setPermissions)
  const clearStoredPermissions = usePermissionStore((state) => state.clearUserPermissions)

  const organizations = useMemo(
    () => data?.items ?? [],
    [data?.items]
  )

  const isForbidden = getHttpStatus(error) === 403
  const hasNoOrganizations = !isLoading && organizations.length === 0
  const isFirstTimeUser = isForbidden || hasNoOrganizations

  // Sync state store when organizations load
  useEffect(() => {
    if (!isLoading && !error) {
      setOrganizations(organizations)
    }
  }, [isLoading, error, organizations, setOrganizations])

  // Update first time user flag after loading finishes
  useEffect(() => {
    if (!isLoading) {
      setFirstTimeUser(isFirstTimeUser)
    }
  }, [isLoading, isFirstTimeUser, setFirstTimeUser])

  // Render skeleton during initial fetch
  if (isLoading) {
    return (
      <div className={cn("space-y-4", className)}>
        <Skeleton className="h-20 w-full" />
        {Array.from({ length: 3 }).map((_, index) => (
          <Skeleton key={index} className="h-28 w-full" />
        ))}
      </div>
    )
  }

  // Real error (not 403)
  if (error && !isForbidden) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <Building2 className="mx-auto h-10 w-10 text-muted-foreground/50" />
        <p className="mt-3 font-medium text-destructive">Unable to load organization context.</p>
        <p className="text-sm text-muted-foreground">{(error as Error).message}</p>
        <Button variant="outline" size="sm" onClick={() => router.refresh()} className="mt-4 gap-2">
          <RefreshCw className="h-4 w-4" />
          Retry
        </Button>
      </Card>
    )
  }

  // Empty state / Personal mode remains valid without a business workspace
  if (isFirstTimeUser) {
    return (
      <Card className={cn("p-12 text-center", className)}>
        <Building2 className="mx-auto h-16 w-16 text-muted-foreground/50" />
        <h3 className="mt-4 text-lg font-semibold">No businesses yet</h3>
        <p className="text-sm text-muted-foreground max-w-md mx-auto">
          You can keep using BizFlow in Personal mode. Create a business only when you are ready to operate one.
        </p>
        <Button 
          onClick={() => router.push(ORGANIZATION_ROUTES.CREATE)} 
          className="mt-4 gap-2"
        >
          <Plus className="h-4 w-4" />
          Create Business
        </Button>
      </Card>
    )
  }

  const canSwitch = organizations.length > 1

  const openBusinessWorkspace = async (org: (typeof organizations)[number]) => {
    setCurrentOrganization(org)
    clearAuthPermissions([])
    clearStoredPermissions()
    await queryClient.invalidateQueries()
    router.push(ORGANIZATION_ROUTES.DETAIL(org.id))
  }

  return (
    <div className={cn("space-y-5", className)}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Organization</h1>
          <p className="text-muted-foreground">
            {canSwitch
              ? "Businesses you can enter as workspaces."
              : "Business workspace available for this account."}
          </p>
        </div>
        <Button onClick={() => router.push(ORGANIZATION_ROUTES.CREATE)} className="gap-2">
          <Plus className="h-4 w-4" />
          Create Business
        </Button>
      </div>

      <div className="grid gap-3">
        {organizations.map((org) => {
          const isActive = currentOrganization?.id === org.id
          return (
          <Card key={org.id} className="transition-colors hover:bg-accent/40">
            <CardHeader className="pb-3">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-md bg-primary/10">
                    <Building2 className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <CardTitle className="text-lg">{org.name}</CardTitle>
                    <CardDescription>{org.slug}</CardDescription>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={org.status === "active" ? "default" : "secondary"}>
                    {org.status}
                  </Badge>
                  {isActive && (
                    <Badge variant="outline" className="gap-1">
                      <LockKeyhole className="h-3 w-3" />
                      Active context
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <p className="max-w-3xl text-sm text-muted-foreground">
                {org.description ||
                  (canSwitch
                    ? "Switch into this business when you want to operate its workspace."
                    : "Switch into this business when you want to operate its workspace.")}
              </p>
              <Button
                variant={isActive ? "default" : "outline"}
                onClick={() => openBusinessWorkspace(org)}
                className="gap-2 sm:shrink-0"
              >
                {isActive ? "Open management" : "Open"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </CardContent>
          </Card>
          )
        })}
      </div>

      {!canSwitch && (
        <Card className="border-dashed">
          <CardContent className="flex items-start gap-3 p-4">
            <LockKeyhole className="mt-0.5 h-4 w-4 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">
              Personal mode remains available from the context switcher even when only one business is available.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
