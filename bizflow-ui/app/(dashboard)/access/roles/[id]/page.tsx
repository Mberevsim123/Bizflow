"use client"

import { useParams } from "next/navigation"
import { RoleDetail } from "@/components/access/role-detail"

export default function RoleDetailPage() {
  const params = useParams()
  return <RoleDetail roleId={params.id as string} />
}