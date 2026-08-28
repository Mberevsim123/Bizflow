"use client"

import { useParams } from "next/navigation"
import { useRole } from "@/features/access/hooks"
import { RoleForm } from "@/components/access/role-form"
import { Skeleton } from "@/components/ui/skeleton"

export default function EditRolePage() {
  const params = useParams()
  const roleId = params.id as string
  const { data: role, isLoading } = useRole(roleId)

  if (isLoading) {
    return <Skeleton className="h-[600px] w-full" />
  }

  if (!role) {
    return <div>Role not found</div>
  }

  return <RoleForm mode="edit" initialData={role} />
}