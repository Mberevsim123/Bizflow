"use client"

import { useParams } from "next/navigation"
import { WarehouseList } from "@/components/organization/warehouse-list"
import { OrganizationSectionPage } from "@/components/organization/organization-section-page"

export default function OrganizationWarehousesPage() {
  const params = useParams()
  const organizationId = params?.id as string

  return (
    <OrganizationSectionPage
      organizationId={organizationId}
      title="Warehouses"
      description="Manage inventory storage locations"
    >
      <WarehouseList organizationId={organizationId} />
    </OrganizationSectionPage>
  )
}
