import { OrganizationList } from "@/components/organization/organization-list"
import { OrganizationWorkspaceEntry } from "@/components/organization/organization-workspace-entry"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Organizations | BizFlow",
  description: "Manage your organizations and teams",
}

export default function OrganizationPage() {
  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 px-4 py-6 sm:px-6 lg:px-8">
      <OrganizationWorkspaceEntry />
      <OrganizationList />
    </div>
  )
}
