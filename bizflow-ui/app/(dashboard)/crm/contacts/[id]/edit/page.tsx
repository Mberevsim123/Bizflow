"use client"

import { useParams } from "next/navigation"
import { ContactForm } from "@/components/crm/contact-form"
import { Skeleton } from "@/components/ui/skeleton"
import { useContact } from "@/features/crm/hooks"

export default function EditContactPage() {
  const params = useParams<{ id: string }>()
  const { data: contact, isLoading, isError } = useContact(params.id)

  if (isLoading) return <Skeleton className="h-64 w-full max-w-2xl" />
  if (isError || !contact) return <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">Contact not found.</div>

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Edit Contact</h1>
        <p className="text-muted-foreground">Update details for {contact.first_name} {contact.last_name}.</p>
      </div>
      <ContactForm initialData={contact} isEditing />
    </div>
  )
}
