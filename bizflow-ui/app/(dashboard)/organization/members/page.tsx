"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { MembershipList } from "@/components/organization/membership-list"
import { useOrganizationStore } from "@/stores"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"

export default function OrganizationMembersPage() {
  const router = useRouter()
  const { currentOrganization, isLoading } = useOrganizationStore()

  if (isLoading) {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <Skeleton className="h-10 w-32" />
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-64 w-full" />
      </div>
    )
  }

  if (!currentOrganization) {
    return (
      <div className="container mx-auto py-6 text-center">
        <p className="text-muted-foreground">No organization selected</p>
        <Button variant="outline" onClick={() => router.push("/organization")} className="mt-4">
          Select Organization
        </Button>
      </div>
    )
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push(`/organization/${currentOrganization.id}`)}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Members</h1>
          <p className="text-muted-foreground">
            Manage members for <span className="font-medium">{currentOrganization.name}</span>
          </p>
        </div>
      </div>

      <MembershipList organizationId={currentOrganization.id} />
    </div>
  )
}