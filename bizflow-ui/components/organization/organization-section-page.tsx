"use client"

import { ReactNode, useEffect } from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Building2 } from "lucide-react"
import { useOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

interface OrganizationSectionPageProps {
  organizationId: string
  title: string
  description: string
  children: ReactNode
}

export function OrganizationSectionPage({
  organizationId,
  title,
  description,
  children,
}: OrganizationSectionPageProps) {
  const router = useRouter()
  const { currentOrganization, setCurrentOrganization } = useOrganizationStore()
  const { data: fetchedOrganization, isLoading, error } = useOrganization(organizationId)
  const organization =
    currentOrganization?.id === organizationId ? currentOrganization : fetchedOrganization

  useEffect(() => {
    if (fetchedOrganization?.id) {
      setCurrentOrganization(fetchedOrganization)
    }
  }, [fetchedOrganization, setCurrentOrganization])

  if (isLoading) {
    return (
      <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
        <Skeleton className="h-10 w-36" />
        <Skeleton className="h-16 w-full max-w-lg" />
        <Skeleton className="h-72 w-full" />
      </div>
    )
  }

  if (error || !organization?.id) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <Card className="p-8 text-center">
          <Building2 className="mx-auto h-10 w-10 text-muted-foreground/60" />
          <p className="mt-3 font-medium">Organization unavailable</p>
          <p className="mt-1 text-sm text-muted-foreground">
            This organization could not be loaded or you do not have access.
          </p>
          <Button variant="outline" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)} className="mt-4">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Organizations
          </Button>
        </Card>
      </div>
    )
  }

  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <Button
            variant="outline"
            size="icon"
            onClick={() => router.push(ORGANIZATION_ROUTES.DETAIL(organization.id))}
            aria-label="Back to organization"
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-2xl font-semibold tracking-normal">{title}</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {description} for <span className="font-medium text-foreground">{organization.name}</span>
            </p>
          </div>
        </div>
      </div>
      {children}
    </div>
  )
}
