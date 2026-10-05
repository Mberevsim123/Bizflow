"use client"

import Link from "next/link"
import type { Route } from "next"
import { LucideIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

interface CustomerPlaceholderPageProps {
  title: string
  description: string
  icon: LucideIcon
  primaryLabel?: string
  primaryHref?: Route<string>
}

export function CustomerPlaceholderPage({
  title,
  description,
  icon: Icon,
  primaryLabel = "Back to Home",
  primaryHref = "/dashboard" as Route,
}: CustomerPlaceholderPageProps) {
  return (
    <div className="mx-auto w-full max-w-5xl space-y-6">
      <div>
        <p className="text-sm font-medium text-muted-foreground">Personal</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 max-w-2xl text-sm text-muted-foreground">{description}</p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex h-11 w-11 items-center justify-center rounded-md bg-muted">
            <Icon className="h-5 w-5 text-muted-foreground" />
          </div>
          <CardTitle className="pt-2">Customer surface</CardTitle>
          <CardDescription>
            This area is separated from internal business operations and will use customer-safe data projections.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild>
            <Link href={primaryHref}>{primaryLabel}</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
