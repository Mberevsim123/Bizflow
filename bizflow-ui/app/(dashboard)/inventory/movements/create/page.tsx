"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { MovementForm } from "@/components/inventory/movement-form"
import { Button } from "@/components/ui/button"

export default function CreateMovementPage() {
  const router = useRouter()

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/inventory/movements")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Movement</h1>
          <p className="text-muted-foreground">Record a new inventory movement</p>
        </div>
      </div>

      <MovementForm
        onSuccess={() => router.push("/inventory/movements")}
        onCancel={() => router.push("/inventory/movements")}
      />
    </div>
  )
}