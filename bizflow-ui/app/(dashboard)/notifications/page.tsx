"use client"

import { Bell } from "lucide-react"
import { CustomerPlaceholderPage } from "@/components/customer/customer-placeholder-page"

export default function NotificationsPage() {
  return (
    <CustomerPlaceholderPage
      title="Notifications"
      description="View account, order, and marketplace updates."
      icon={Bell}
    />
  )
}
