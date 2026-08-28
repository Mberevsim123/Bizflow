"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { OpportunityList } from "@/components/crm/opportunity-list"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function OpportunitiesPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Opportunities</h1>
          <p className="text-muted-foreground">
            Manage your sales pipeline.
          </p>
        </div>
        <Button asChild>
          <Link href={CRM_ROUTES.OPPORTUNITY_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Opportunity
          </Link>
        </Button>
      </div>

      <OpportunityList />
    </div>
  )
}