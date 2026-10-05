"use client"

import Link from "next/link"
import type { Route } from "next"
import { Building2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useOrganizationStore } from "@/stores"

export default function SettingsOrganizationPage() {
  const currentOrganization = useOrganizationStore((state) => state.currentOrganization)

  return (
    <div className="mx-auto w-full max-w-5xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Organization Settings</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Manage the active business workspace.
        </p>
      </div>

      <Card>
        <CardHeader>
          <Building2 className="h-5 w-5 text-muted-foreground" />
          <CardTitle>{currentOrganization?.name || "No active business"}</CardTitle>
          <CardDescription>
            Switch into a business context before managing organization settings.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild>
            <Link href={"/organization" as Route}>Open Businesses</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
