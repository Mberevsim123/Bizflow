"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { CountForm } from "@/components/inventory/count-form"
import { Button } from "@/components/ui/button"

export default function CreateCountPage() {
  const router = useRouter()

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/inventory/counts")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Inventory Count</h1>
          <p className="text-muted-foreground">Schedule a new inventory counting cycle</p>
        </div>
      </div>

      <CountForm
        onSuccess={() => router.push("/inventory/counts")}
        onCancel={() => router.push("/inventory/counts")}
      />
    </div>
  )
}