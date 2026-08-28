"use client"

import { Button } from "@/components/ui/button"
import { Plus } from "lucide-react"
import Link from "next/link"
import { ContactList } from "@/components/crm/contact-list"

export default function ContactsPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Contacts</h1>
          <p className="text-muted-foreground">
            Manage your contacts across customers and suppliers.
          </p>
        </div>
        <Button asChild>
          <Link href="/crm/contacts/create">
            <Plus className="mr-2 h-4 w-4" />
            Create Contact
          </Link>
        </Button>
      </div>

      <ContactList />
    </div>
  )
}