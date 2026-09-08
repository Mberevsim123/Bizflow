"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
  FormDescription,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createLeadSchema,
  updateLeadSchema,
  type CreateLead,
  type UpdateLead,
} from "@/features/crm/schemas"
import { useCreateLead, useUpdateLead } from "@/features/crm/hooks"
import { LEAD_STATUSES, LEAD_SOURCES, CRM_ROUTES } from "@/features/crm/constants"
import type { Lead } from "@/features/crm/schemas"
import { cn } from "@/lib/utils"

interface LeadFormProps {
  className?: string
  initialData?: Lead
  isEditing?: boolean
}

export function LeadForm({ className, initialData, isEditing = false }: LeadFormProps) {
  const router = useRouter()
  const createMutation = useCreateLead()
  const updateMutation = useUpdateLead()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateLead | UpdateLead>({
    resolver: zodResolver((isEditing ? updateLeadSchema : createLeadSchema) as never) as never,
    defaultValues: {
      company_name: initialData?.company_name || "",
      contact_name: initialData?.contact_name || "",
      email: initialData?.email || "",
      phone: initialData?.phone || "",
      source: initialData?.source || "OTHER",
      status: initialData?.status || "NEW",
      score: initialData?.score || 0,
      industry: initialData?.industry || "",
      company_size: initialData?.company_size || "",
      notes: initialData?.notes || "",
      assigned_to: initialData?.assigned_to || undefined,
      metadata_: initialData?.metadata_ || null,
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        company_name: initialData.company_name,
        contact_name: initialData.contact_name,
        email: initialData.email || "",
        phone: initialData.phone || "",
        source: initialData.source || "OTHER",
        status: initialData.status || "NEW",
        score: initialData.score || 0,
        industry: initialData.industry || "",
        company_size: initialData.company_size || "",
        notes: initialData.notes || "",
        assigned_to: initialData.assigned_to || undefined,
        metadata_: initialData.metadata_ || null,
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateLead | UpdateLead) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data: data as UpdateLead },
        {
          onSuccess: () => {
            router.push(CRM_ROUTES.LEAD_DETAIL(initialData.id))
          },
        }
      )
    } else {
      createMutation.mutate(data as CreateLead, {
        onSuccess: (result) => {
          router.push(CRM_ROUTES.LEAD_DETAIL(result.data.id))
        },
      })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {/* Company & Contact */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="company_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Company Name *</FormLabel>
                <FormControl>
                  <Input placeholder="Enter company name" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="contact_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Contact Name *</FormLabel>
                <FormControl>
                  <Input placeholder="Contact person name" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Contact Details */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="email"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Email</FormLabel>
                <FormControl>
                  <Input type="email" placeholder="lead@example.com" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="phone"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Phone</FormLabel>
                <FormControl>
                  <Input placeholder="+1234567890" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Source & Status */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="source"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Lead Source</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select source" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {LEAD_SOURCES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>
                        {s.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="status"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Lead Status</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select status" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {LEAD_STATUSES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>
                        {s.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Score & Industry */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="score"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Lead Score (0-100)</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    min={0}
                    max={100}
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                  />
                </FormControl>
                <FormDescription className="text-xs">
                  Higher score = more qualified lead
                </FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="industry"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Industry</FormLabel>
                <FormControl>
                  <Input placeholder="Technology" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Company Size & Notes */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="company_size"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Company Size</FormLabel>
                <FormControl>
                  <Input placeholder="1-10, 11-50, 51-200, 201-500, 500+" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="assigned_to"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Assigned To</FormLabel>
                <FormControl>
                  <Input placeholder="User ID" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <FormField
          control={form.control}
          name="notes"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Notes</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Additional notes about the lead"
                  className="min-h-24"
                  disabled={isPending}
                  {...field}
                  value={String(field.value ?? "")}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <div className="flex gap-4 pt-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Lead" : "Create Lead"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save lead. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}