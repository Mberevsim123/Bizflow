"use client"

import { useParams } from "next/navigation"
import { MembershipList } from "@/components/organization/membership-list"
import { OrganizationSectionPage } from "@/components/organization/organization-section-page"

export default function OrganizationMembersPage() {
  const params = useParams()
  const organizationId = params?.id as string

  return (
    <OrganizationSectionPage
      organizationId={organizationId}
      title="Members"
      description="Manage organization members"
    >
      <MembershipList organizationId={organizationId} />
    </OrganizationSectionPage>
  )
}
