"use client"

import { useParams } from "next/navigation"
import { OrganizationDetail } from "@/components/organization/organization-detail"

export default function OrganizationDetailPage() {
  const params = useParams()
  const organizationId = params?.id as string

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      <OrganizationDetail organizationId={organizationId} />
    </div>
  )
}
