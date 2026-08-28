import { OrganizationList } from "@/components/organization/organization-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Organizations | BizFlow",
  description: "Manage your organizations and teams",
}

export default function OrganizationPage() {
  return (
    <div className="container mx-auto py-6 space-y-6">
      <OrganizationList />
    </div>
  )
}