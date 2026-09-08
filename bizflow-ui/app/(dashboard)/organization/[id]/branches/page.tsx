"use client"

import { useParams } from "next/navigation"
import { BranchList } from "@/components/organization/branch-list"
import { OrganizationSectionPage } from "@/components/organization/organization-section-page"

export default function OrganizationBranchesPage() {
  const params = useParams()
  const organizationId = params?.id as string

  return (
    <OrganizationSectionPage
      organizationId={organizationId}
      title="Branches"
      description="Manage branch locations"
    >
      <BranchList organizationId={organizationId} />
    </OrganizationSectionPage>
  )
}
