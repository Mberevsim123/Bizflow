import { RoleList } from "@/components/access/role-list"
import { Metadata } from "next"

export const metadata: Metadata = {
  title: "Roles | Access Control",
  description: "Manage organization roles and permissions",
}

export default function RolesPage() {
  return <RoleList />
}