"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { Plus, Building2, Users, Warehouse, GitBranch } from "lucide-react"
import { useOrganizations } from "@/features/organization/hooks"
import { useOrganizationStore } from "@/stores"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

interface OrganizationListProps {
  className?: string
}

export function OrganizationList({ className }: OrganizationListProps) {
  const router = useRouter()
  const { data: rawData, isLoading, error } = useOrganizations()
  const { setOrganizations, setFirstTimeUser } = useOrganizationStore()

  // Safely resolve organizations array across envelope structures
  // ({ items: [...] } vs { data: { items: [...] } } vs { data: [...] } vs [...])
  const organizations: any[] = Array.isArray(rawData)
    ? rawData
    : Array.isArray((rawData as any)?.data)
    ? (rawData as any).data
    : Array.isArray((rawData as any)?.items)
    ? (rawData as any).items
    : Array.isArray((rawData as any)?.data?.items)
    ? (rawData as any).data.items
    : []

  const isForbidden = error && (error as any)?.response?.status === 403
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
      <div className={cn("grid gap-4 sm:grid-cols-2 lg:grid-cols-3", className)}>
        {Array.from({ length: 6 }).map((_, index) => (
          <Skeleton key={index} className="h-48 w-full" />
        ))}
      </div>
    )
  }

  // Real error (not 403)
  if (error && !isForbidden) {
    return (
      <Card className={cn("p-8 text-center", className)}>
        <p className="text-destructive">Failed to load organizations</p>
        <p className="text-sm text-muted-foreground">{(error as Error).message}</p>
      </Card>
    )
  }

  // Empty state / First-time user view
  if (isFirstTimeUser) {
    return (
      <Card className={cn("p-12 text-center", className)}>
        <Building2 className="mx-auto h-16 w-16 text-muted-foreground/50" />
        <h3 className="mt-4 text-lg font-semibold">Welcome to BizFlow</h3>
        <p className="text-sm text-muted-foreground max-w-md mx-auto">
          You don't have any organizations yet. Create your first organization to get started.
        </p>
        <Button 
          onClick={() => router.push(ORGANIZATION_ROUTES.CREATE)} 
          className="mt-4 gap-2"
        >
          <Plus className="h-4 w-4" />
          Create Organization
        </Button>
      </Card>
    )
  }

  // User has organizations
  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Organizations</h1>
          <p className="text-muted-foreground">Manage your organizations</p>
        </div>
        <Button onClick={() => router.push(ORGANIZATION_ROUTES.CREATE)} className="gap-2">
          <Plus className="h-4 w-4" />
          Create Organization
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {organizations.map((org) => {
          const memberCount = org.memberships?.length ?? org.members_count ?? 0
          const branchCount = org.branches?.length ?? org.branches_count ?? 0
          const warehouseCount = org.warehouses?.length ?? org.warehouses_count ?? 0

          return (
            <Card
              key={org.id}
              className="cursor-pointer transition-colors hover:bg-accent/50"
              onClick={() => router.push(ORGANIZATION_ROUTES.DETAIL(org.id))}
            >
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                      <Building2 className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <CardTitle className="text-lg">{org.name}</CardTitle>
                      <CardDescription>{org.slug}</CardDescription>
                    </div>
                  </div>
                  <Badge variant={org.status === "active" ? "default" : "secondary"}>
                    {org.status}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                {org.description && (
                  <p className="line-clamp-2 text-sm text-muted-foreground">{org.description}</p>
                )}
                <div className="mt-4 flex gap-4 text-sm text-muted-foreground">
                  <span className="flex items-center gap-1">
                    <Users className="h-4 w-4" />
                    <span>{memberCount} Members</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <GitBranch className="h-4 w-4" />
                    <span>{branchCount} Branches</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <Warehouse className="h-4 w-4" />
                    <span>{warehouseCount} Warehouses</span>
                  </span>
                </div>
              </CardContent>
            </Card>
          )
        })}
      </div>
    </div>
  )
}