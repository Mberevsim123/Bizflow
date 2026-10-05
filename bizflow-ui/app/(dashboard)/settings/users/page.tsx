"use client"

import Link from "next/link"
import type { Route } from "next"
import { Shield } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

export default function SettingsUsersPage() {
  return (
    <div className="mx-auto w-full max-w-5xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Users and Roles</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Manage business users through the Access workspace.
        </p>
      </div>

      <Card>
        <CardHeader>
          <Shield className="h-5 w-5 text-muted-foreground" />
          <CardTitle>Access Control</CardTitle>
          <CardDescription>
            User, role, and permission management belongs to an active business workspace.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild>
            <Link href={"/access" as Route}>Open Access</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
