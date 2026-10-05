"use client"

import { UserCircle } from "lucide-react"
import { CustomerPlaceholderPage } from "@/components/customer/customer-placeholder-page"

export default function ProfilePage() {
  return (
    <CustomerPlaceholderPage
      title="Profile"
      description="Manage your personal BizFlow account information and customer preferences."
      icon={UserCircle}
    />
  )
}
