"use client"

import { useParams } from "next/navigation"
import { SupplierDetail } from "@/components/crm/supplier-detail"

export default function SupplierDetailPage() {
  const params = useParams()
  const id = params.id as string

  return <SupplierDetail id={id} />
}