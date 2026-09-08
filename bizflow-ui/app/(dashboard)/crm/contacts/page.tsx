"use client"

import Link from "next/link"
import { Plus } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ContactList } from "@/components/crm/contact-list"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function ContactsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Contacts</h1>
          <p className="text-muted-foreground">Manage contacts across customers and suppliers.</p>
        </div>
        <Button asChild>
          <Link href={CRM_ROUTES.CONTACT_CREATE}>
            <Plus className="mr-2 h-4 w-4" />
            Create Contact
          </Link>
        </Button>
      </div>
      <ContactList />
    </div>
  )
}
