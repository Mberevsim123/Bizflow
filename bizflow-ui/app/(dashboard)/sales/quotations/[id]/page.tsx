"use client"

import { useParams } from "next/navigation"
import { QuotationDetail } from "@/components/sales/quotation-detail"

export default function QuotationDetailPage() {
  const params = useParams()
  const id = params.id as string

  return <QuotationDetail id={id} />
}