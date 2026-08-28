"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { LeadList } from "@/components/crm/lead-list"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function LeadsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Leads</h1>
          <p className="text-muted-foreground">
            Track and convert leads into customers.
          </p>
        </div>
        <Button asChild>
          <Link href={CRM_ROUTES.LEAD_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Lead
          </Link>
        </Button>
      </div>

      <LeadList />
    </div>
  )
}