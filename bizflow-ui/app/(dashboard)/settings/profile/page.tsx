"use client"

import { UserCircle } from "lucide-react"
import { CustomerPlaceholderPage } from "@/components/customer/customer-placeholder-page"

export default function SettingsProfilePage() {
  return (
    <CustomerPlaceholderPage
      title="Profile Settings"
      description="Manage your personal account profile and preferences."
      icon={UserCircle}
    />
  )
}
