"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft, ClipboardList } from "lucide-react"
import { CountForm } from "@/components/inventory/count-form"
import { Button } from "@/components/ui/button"
import { EnterprisePage } from "@/components/shared/enterprise-ui"
import { InventoryPageHeader } from "@/components/inventory/inventory-ui"

export default function CreateCountPage() {
  const router = useRouter()

  return (
    <EnterprisePage>
      <InventoryPageHeader
        title="Create Inventory Count"
        description="Schedule a warehouse count for physical stock verification."
        icon={ClipboardList}
        actions={
          <Button variant="outline" onClick={() => router.push("/inventory/counts")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Counts
          </Button>
        }
      />

      <CountForm
        onSuccess={() => router.push("/inventory/counts")}
        onCancel={() => router.push("/inventory/counts")}
      />
    </EnterprisePage>
  )
}
