"use client"

import { useParams } from "next/navigation"
import { OrganizationRolesPanel } from "@/components/organization/organization-roles-panel"
import { OrganizationSectionPage } from "@/components/organization/organization-section-page"

export default function OrganizationRolesPage() {
  const params = useParams()
  const organizationId = params?.id as string

  return (
    <OrganizationSectionPage
      organizationId={organizationId}
      title="Roles & Permissions"
      description="Manage organization roles and permission sets"
    >
      <OrganizationRolesPanel />
    </OrganizationSectionPage>
  )
}
