"use client"

import { useParams } from "next/navigation"
import { OpportunityDetail } from "@/components/crm/opportunity-detail"

export default function OpportunityDetailPage() {
  const params = useParams()
  const id = params.id as string

  return <OpportunityDetail id={id} />
}