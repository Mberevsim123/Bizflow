"use client"

import { useRouter } from "next/navigation"
import { ContactForm } from "@/components/crm/contact-form"
import { CRM_ROUTES } from "@/features/crm/constants"

export default function CreateContactPage() {
  const router = useRouter()

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Create Contact</h1>
        <p className="text-muted-foreground">Add a contact to a customer or supplier.</p>
      </div>
      <ContactForm onSuccess={() => router.push(CRM_ROUTES.CONTACTS)} />
    </div>
  )
}
