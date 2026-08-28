import { AccessDashboard } from "@/components/access/access-dashboard"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Access Control",
  description: "Manage roles, permissions, and user access",
}

export default function AccessPage() {
  return <AccessDashboard />
}