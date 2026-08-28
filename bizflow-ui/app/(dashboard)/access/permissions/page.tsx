import { PermissionList } from "@/components/access/permission-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Permissions | Access Control",
  description: "View all system permissions",
}

export default function PermissionsPage() {
  return <PermissionList />
}