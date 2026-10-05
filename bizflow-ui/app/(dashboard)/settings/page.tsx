"use client"

import Link from "next/link"
import type { Route } from "next"
import { Building2, Shield, UserCircle } from "lucide-react"
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

const settingsAreas = [
  {
    title: "Profile",
    description: "Manage your personal account settings.",
    href: "/profile",
    icon: UserCircle,
  },
  {
    title: "Organization",
    description: "Open the active business organization workspace.",
    href: "/organization",
    icon: Building2,
  },
  {
    title: "Users and roles",
    description: "Manage business access through organization roles.",
    href: "/access",
    icon: Shield,
  },
] as const

export default function SettingsPage() {
  return (
    <div className="mx-auto w-full max-w-5xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Choose the personal or business settings area you want to manage.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {settingsAreas.map((area) => {
          const Icon = area.icon
          return (
            <Link key={area.href} href={area.href as Route} className="block">
              <Card className="h-full transition-colors hover:border-primary/40 hover:bg-muted/40">
                <CardHeader>
                  <Icon className="h-5 w-5 text-muted-foreground" />
                  <CardTitle className="text-base">{area.title}</CardTitle>
                  <CardDescription>{area.description}</CardDescription>
                </CardHeader>
              </Card>
            </Link>
          )
        })}
      </div>
    </div>
  )
}
