"use client"

import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeft, Edit } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { useContact } from "@/features/crm/hooks"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function ContactDetailPage() {
  const params = useParams<{ id: string }>()
  const { data: contact, isLoading, isError } = useContact(params.id)

  if (isLoading) return <Skeleton className="h-48 w-full" />
  if (isError || !contact) return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Contact not found.</div>

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <Button variant="ghost" size="icon" asChild>
            <Link href={CRM_ROUTES.CONTACTS} aria-label="Back to contacts"><ArrowLeft className="h-4 w-4" /></Link>
          </Button>
          <div>
            <h1 className="text-3xl font-bold tracking-tight">{contact.first_name} {contact.last_name}</h1>
            <p className="text-muted-foreground">{contact.job_title || "Contact"}</p>
          </div>
        </div>
        <Button variant="outline" asChild>
          <Link href={CRM_ROUTES.CONTACT_EDIT(contact.id)}><Edit className="mr-2 h-4 w-4" />Edit</Link>
        </Button>
      </div>
      <div className="grid gap-4 rounded-lg border p-6 sm:grid-cols-2">
        <div><p className="text-sm font-medium">Email</p><p className="text-sm text-muted-foreground">{contact.email || "Not provided"}</p></div>
        <div><p className="text-sm font-medium">Phone</p><p className="text-sm text-muted-foreground">{contact.phone || contact.mobile || "Not provided"}</p></div>
        <div><p className="text-sm font-medium">Department</p><p className="text-sm text-muted-foreground">{contact.department || "Not provided"}</p></div>
        <div><p className="text-sm font-medium">Status</p><p className="text-sm text-muted-foreground">{contact.is_active ? "Active" : "Inactive"}</p></div>
        {contact.notes && <div className="sm:col-span-2"><p className="text-sm font-medium">Notes</p><p className="whitespace-pre-wrap text-sm text-muted-foreground">{contact.notes}</p></div>}
      </div>
    </div>
  )
}
