"use client"

import { useRouter } from "next/navigation"
import { ArrowLeft } from "lucide-react"
import { TransferForm } from "@/components/inventory/transfer-form"
import { Button } from "@/components/ui/button"

export default function CreateTransferPage() {
  const router = useRouter()

  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="outline" size="icon" onClick={() => router.push("/inventory/transfers")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold">Create Transfer</h1>
          <p className="text-muted-foreground">Transfer stock between warehouses</p>
        </div>
      </div>

      <TransferForm
        onSuccess={() => router.push("/inventory/transfers")}
        onCancel={() => router.push("/inventory/transfers")}
      />
    </div>
  )
}