"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { SupplierList } from "@/components/crm/supplier-list"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function SuppliersPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Suppliers</h1>
          <p className="text-muted-foreground">
            Manage your supplier relationships.
          </p>
        </div>
        <Button asChild>
          <Link href={CRM_ROUTES.SUPPLIER_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Supplier
          </Link>
        </Button>
      </div>

      <SupplierList />
    </div>
  )
}