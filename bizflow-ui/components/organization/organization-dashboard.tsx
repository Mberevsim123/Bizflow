"use client"

import { OrganizationDetail } from "./organization-detail"

interface OrganizationDashboardProps {
  organizationId: string
  className?: string
}

export function OrganizationDashboard({
  organizationId,
  className,
}: OrganizationDashboardProps) {
  return <OrganizationDetail organizationId={organizationId} className={className} />
}
