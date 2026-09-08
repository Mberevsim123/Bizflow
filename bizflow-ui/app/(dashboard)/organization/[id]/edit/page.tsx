"use client"

import { useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import { ArrowLeft, ShieldAlert } from "lucide-react"
import { useOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { OrganizationForm } from "@/components/organization/organization-form"
import { PermissionGuard } from "@/components/access/permission-guard"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useOrganizationStore } from "@/stores"

export default function EditOrganizationPage() {
  const params = useParams()
  const router = useRouter()
  const organizationId = params?.id as string
  const { setCurrentOrganization } = useOrganizationStore()
  const { data: organization, isLoading, error } = useOrganization(organizationId)

  useEffect(() => {
    if (organization?.id) {
      setCurrentOrganization(organization)
    }
  }, [organization, setCurrentOrganization])

  if (isLoading) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <Skeleton className="mb-6 h-10 w-44" />
        <Skeleton className="h-[420px] w-full" />
      </div>
    )
  }

  if (error || !organization?.id) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <Card className="p-8 text-center">
          <ShieldAlert className="mx-auto h-10 w-10 text-muted-foreground/60" />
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
    <PermissionGuard permission="org.organization.update">
      <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <Button
          variant="ghost"
          onClick={() => router.push(ORGANIZATION_ROUTES.DETAIL(organization.id))}
          className="mb-4 gap-2 px-0"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Organization
        </Button>
        <OrganizationForm mode="edit" initialData={organization} />
      </div>
    </PermissionGuard>
  )
}
