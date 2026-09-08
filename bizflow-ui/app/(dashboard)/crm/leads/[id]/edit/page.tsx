"use client"

import { useParams } from "next/navigation"
import { LeadForm } from "@/components/crm/lead-form"
import { useLead } from "@/features/crm/hooks"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditLeadPage() {
  const params = useParams<{ id: string }>()
  const id = params.id
  const { data: lead, isLoading, isError } = useLead(id)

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

  if (isError || !lead) {
    return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Lead not found.</div>
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Lead</h1>
        <p className="text-muted-foreground">Update details for {lead.company_name}.</p>
      </div>
      <LeadForm initialData={lead} isEditing />
    </div>
  )
}
