"use client"

import { useParams } from "next/navigation"
import { LeadDetail } from "@/components/crm/lead-detail"

export default function LeadDetailPage() {
  const params = useParams()
  const id = params.id as string

  return <LeadDetail id={id} />
}