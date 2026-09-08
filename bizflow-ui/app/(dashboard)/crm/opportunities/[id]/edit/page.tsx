"use client"

import { useParams } from "next/navigation"
import { OpportunityForm } from "@/components/crm/opportunity-form"
import { useOpportunity, useCustomers } from "@/features/crm/hooks"
import { useOrganizationStore } from "@/stores"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditOpportunityPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const { currentOrganization } = useOrganizationStore()
  const { data: opportunity, isLoading, isError } = useOpportunity(id)
  const { data: customersData } = useCustomers(currentOrganization?.id || "", { limit: 100, offset: 0 })

  if (isLoading) {
    return (
      <div className="max-w-2xl space-y-6">
        <div>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="mt-2 h-4 w-64" />
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      </div>
    )
  }

  if (isError || !opportunity) {
    return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Opportunity not found.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Opportunity</h1>
        <p className="text-muted-foreground">Update details for {opportunity.name}.</p>
      </div>
      <OpportunityForm
        initialData={opportunity}
        customers={(customersData?.items || []).map((customer) => ({ id: customer.id, display_name: customer.display_name }))}
        isEditing
      />
    </div>
  )
}
