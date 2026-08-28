"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { QuotationList } from "@/components/sales/quotation-list"
import { SALES_ROUTES } from "@/features/sales/constants"

export default function QuotationsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Quotations</h1>
          <p className="text-muted-foreground">
            Manage customer quotations and convert to orders.
          </p>
        </div>
        <Button asChild>
          <Link href={SALES_ROUTES.QUOTATION_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Quotation
          </Link>
        </Button>
      </div>

      <QuotationList />
    </div>
  )
}