"use client"

import { LeadForm } from "@/components/crm/lead-form"

export default function CreateLeadPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Lead</h1>
        <p className="text-muted-foreground">
          Add a new lead to track potential customers.
        </p>
      </div>

      <LeadForm />
    </div>
  )
}