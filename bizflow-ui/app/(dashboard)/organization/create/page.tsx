"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { OrganizationForm } from "@/components/organization/organization-form"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import { Button } from "@/components/ui/button"

export default function CreateOrganizationPage() {
  const router = useRouter()

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push(ORGANIZATION_ROUTES.LIST)} aria-label="Back to organizations">
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Organization</h1>
          <p className="text-muted-foreground">Set up a new organization to get started</p>
        </div>
      </div>

      <OrganizationForm mode="create" className="mt-6" />
    </div>
  )
}
