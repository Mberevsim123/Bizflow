"use client"

import { OpportunityForm } from "@/components/crm/opportunity-form"
import { useCustomers } from "@/features/crm/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"

export default function CreateOpportunityPage() {
  const { currentOrganization } = useOrganizationStore()

  const { data: customersData, isLoading } = useCustomers({
    organizationId: currentOrganization?.id || "",
    page: 1,
    pageSize: 100,
  })

  const customers = customersData?.items || []

  if (isLoading) {
    return (
      <div className="space-y-6 max-w-2xl">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Opportunity</h1>
        <p className="text-muted-foreground">
          Create a new sales opportunity.
        </p>
      </div>

      <OpportunityForm
        customers={customers.map((c) => ({
          id: c.id,
          display_name: c.display_name,
        }))}
      />
    </div>
  )
}