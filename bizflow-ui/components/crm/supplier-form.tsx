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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createSupplierSchema,
  updateSupplierSchema,
  type CreateSupplierFormValues,
  type UpdateSupplierFormValues,
} from "@/features/crm/schemas"
import { useCreateSupplier, useUpdateSupplier } from "@/features/crm/hooks"
import { CUSTOMER_STATUSES, PAYMENT_TERMS, CRM_ROUTES } from "@/features/crm/constants"
import type { Supplier } from "@/features/crm/schemas"
import { cn } from "@/lib/utils"

interface SupplierFormProps {
  className?: string
  initialData?: Supplier
  isEditing?: boolean
}

export function SupplierForm({ className, initialData, isEditing = false }: SupplierFormProps) {
  const router = useRouter()
  const createMutation = useCreateSupplier()
  const updateMutation = useUpdateSupplier()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateSupplierFormValues | UpdateSupplierFormValues>({
    resolver: zodResolver(isEditing ? updateSupplierSchema : createSupplierSchema),
    defaultValues: {
      company_name: initialData?.company_name || "",
      display_name: initialData?.display_name || "",
      email: initialData?.email || "",
      phone: initialData?.phone || "",
      website: initialData?.website || "",
      industry: initialData?.industry || "",
      status: initialData?.status || "ACTIVE",
      payment_terms: initialData?.payment_terms || undefined,
      lead_time_days: initialData?.lead_time_days || undefined,
      address_line1: initialData?.address_line1 || "",
      address_line2: initialData?.address_line2 || "",
      city: initialData?.city || "",
      state: initialData?.state || "",
      country: initialData?.country || "",
      postal_code: initialData?.postal_code || "",
      metadata_: initialData?.metadata_ || null,
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        company_name: initialData.company_name,
        display_name: initialData.display_name || "",
        email: initialData.email || "",
        phone: initialData.phone || "",
        website: initialData.website || "",
        industry: initialData.industry || "",
        status: initialData.status || "ACTIVE",
        payment_terms: initialData.payment_terms || undefined,
        lead_time_days: initialData.lead_time_days || undefined,
        address_line1: initialData.address_line1 || "",
        address_line2: initialData.address_line2 || "",
        city: initialData.city || "",
        state: initialData.state || "",
        country: initialData.country || "",
        postal_code: initialData.postal_code || "",
        metadata_: initialData.metadata_ || null,
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateSupplierFormValues | UpdateSupplierFormValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data: data as UpdateSupplierFormValues },
        {
          onSuccess: () => {
            router.push(CRM_ROUTES.SUPPLIER_DETAIL(initialData.id))
          },
        }
      )
    } else {
      createMutation.mutate(data as CreateSupplierFormValues, {
        onSuccess: (result) => {
          router.push(CRM_ROUTES.SUPPLIER_DETAIL(result.data.id))
        },
      })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {/* Basic Information */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="company_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Company Name *</FormLabel>
                <FormControl>
                  <Input placeholder="Enter company name" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="display_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Display Name</FormLabel>
                <FormControl>
                  <Input placeholder="Display name" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormDescription className="text-xs">
                  If not provided, company name will be used
                </FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="email"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Email</FormLabel>
                <FormControl>
                  <Input type="email" placeholder="supplier@example.com" disabled={isPending} {...field} value={String(field.value ?? "")} />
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

        {/* Classification */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="status"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Status</FormLabel>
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
                    {CUSTOMER_STATUSES.map((s) => (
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

        {/* Payment & Lead Time */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="payment_terms"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Payment Terms</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  value={field.value || undefined}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select terms" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {PAYMENT_TERMS.map((p) => (
                      <SelectItem key={p.value} value={p.value}>
                        {p.label}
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
            name="lead_time_days"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Lead Time (Days)</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={String(field.value ?? "")}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || undefined)}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Tax & Website */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="website"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Website</FormLabel>
                <FormControl>
                  <Input placeholder="https://example.com" disabled={isPending} {...field} value={String(field.value ?? "")} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Address */}
        <div className="space-y-4">
          <FormLabel>Address</FormLabel>
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField
              control={form.control}
              name="address_line1"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Address Line 1</FormLabel>
                  <FormControl>
                    <Input placeholder="123 Main St" disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="address_line2"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Address Line 2</FormLabel>
                  <FormControl>
                    <Input placeholder="Suite 100" disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-4">
            <FormField
              control={form.control}
              name="city"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>City</FormLabel>
                  <FormControl>
                    <Input placeholder="New York" disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="state"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>State</FormLabel>
                  <FormControl>
                    <Input placeholder="NY" disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="country"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Country</FormLabel>
                  <FormControl>
                    <Input placeholder="US" maxLength={2} disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="postal_code"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Postal Code</FormLabel>
                  <FormControl>
                    <Input placeholder="10001" disabled={isPending} {...field} value={String(field.value ?? "")} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </div>
        </div>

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
            {isEditing ? "Update Supplier" : "Create Supplier"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save supplier. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}