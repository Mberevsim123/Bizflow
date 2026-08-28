"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { OrganizationForm } from "@/components/organization/organization-form"
import { Button } from "@/components/ui/button"

export default function CreateOrganizationPage() {
  const router = useRouter()

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/organization")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Organization</h1>
          <p className="text-muted-foreground">Set up a new organization to get started</p>
        </div>
      </div>

      <OrganizationForm mode="create" />
    </div>
  )
}