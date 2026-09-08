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
  createCustomerSchema,
  updateCustomerSchema,
  type CreateCustomer,
  type UpdateCustomer,
} from "@/features/crm/schemas"
import { useCreateCustomer, useUpdateCustomer } from "@/features/crm/hooks"
import {
  CUSTOMER_TYPES,
  CUSTOMER_STATUSES,
  PAYMENT_TERMS,
  CRM_ROUTES,
} from "@/features/crm/constants"
import type { Customer } from "@/features/crm/schemas"
import { cn } from "@/lib/utils"

interface CustomerFormProps {
  className?: string
  initialData?: Partial<Customer>
  isEditing?: boolean
  organizationId?: string
  onSuccess?: (customerData: CreateCustomer) => void
}

export function CustomerForm({
  className,
  initialData,
  isEditing = false,
  onSuccess,
}: CustomerFormProps) {
  const router = useRouter()
  const createMutation = useCreateCustomer()
  const updateMutation = useUpdateCustomer()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateCustomer | UpdateCustomer>({
    resolver: zodResolver(isEditing ? updateCustomerSchema : createCustomerSchema),
    defaultValues: {
      customer_type: initialData?.customer_type || "BUSINESS",
      display_name: initialData?.display_name || "",
      company_name: initialData?.company_name || null,
      email: initialData?.email || null,
      phone: initialData?.phone || null,
      website: initialData?.website || null,
      industry: initialData?.industry || null,
      employee_count: initialData?.employee_count ?? undefined,
      annual_revenue: initialData?.annual_revenue ?? undefined,
      status: initialData?.status || "ACTIVE",
      payment_terms: initialData?.payment_terms || null,
      credit_limit: initialData?.credit_limit ?? undefined,
      address_line1: initialData?.address_line1 || null,
      address_line2: initialData?.address_line2 || null,
      city: initialData?.city || null,
      state: initialData?.state || null,
      country: initialData?.country || null,
      postal_code: initialData?.postal_code || null,
      billing_address: initialData?.billing_address || null,
      shipping_address: initialData?.shipping_address || null,
      metadata_: initialData?.metadata_ || null,
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        customer_type: initialData.customer_type || "BUSINESS",
        display_name: initialData.display_name || "",
        company_name: initialData.company_name || null,
        email: initialData.email || null,
        phone: initialData.phone || null,
        website: initialData.website || null,
        industry: initialData.industry || null,
        employee_count: initialData.employee_count ?? undefined,
        annual_revenue: initialData.annual_revenue ?? undefined,
        status: initialData.status || "ACTIVE",
        payment_terms: initialData.payment_terms || null,
        credit_limit: initialData.credit_limit ?? undefined,
        address_line1: initialData.address_line1 || null,
        address_line2: initialData.address_line2 || null,
        city: initialData.city || null,
        state: initialData.state || null,
        country: initialData.country || null,
        postal_code: initialData.postal_code || null,
        billing_address: initialData.billing_address || null,
        shipping_address: initialData.shipping_address || null,
        metadata_: initialData.metadata_ || null,
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateCustomer | UpdateCustomer) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id!, data: data as UpdateCustomer },
        {
          onSuccess: () => {
            router.push(CRM_ROUTES.CUSTOMER_DETAIL(initialData.id!))
          },
        }
      )
    } else {
      createMutation.mutate(
        data as CreateCustomer,
        {
          onSuccess: (response) => {
            const customer = response.data
            onSuccess?.(customer)
            router.push(CRM_ROUTES.CUSTOMER_DETAIL(customer.id))
          },
        }
      )
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {/* Basic Information */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="display_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Display Name *</FormLabel>
                <FormControl>
                  <Input
                    placeholder="Enter display name"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="company_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Company Name</FormLabel>
                <FormControl>
                  <Input
                    placeholder="Enter company name"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
                </FormControl>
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
                  <Input
                    type="email"
                    placeholder="customer@example.com"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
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
                  <Input
                    placeholder="+1234567890"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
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
            name="customer_type"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Customer Type</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select type" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {CUSTOMER_TYPES.map((t) => (
                      <SelectItem key={t.value} value={t.value}>
                        {t.label}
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
        </div>

        {/* Business Details */}
        <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="industry"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Industry</FormLabel>
                <FormControl>
                  <Input
                    placeholder="Technology"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="employee_count"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Employees</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => {
                      const val = e.target.value
                      field.onChange(val ? parseInt(val, 10) : undefined)
                    }}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="annual_revenue"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Annual Revenue</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => {
                      const val = e.target.value
                      field.onChange(val ? parseFloat(val) : undefined)
                    }}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Payment & Credit */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="payment_terms"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Payment Terms</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  value={field.value ?? undefined}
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
            name="credit_limit"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Credit Limit</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => {
                      const val = e.target.value
                      field.onChange(val ? parseFloat(val) : undefined)
                    }}
                  />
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
                    <Input
                      placeholder="123 Main St"
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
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
                    <Input
                      placeholder="Suite 100"
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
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
                    <Input
                      placeholder="New York"
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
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
                    <Input
                      placeholder="NY"
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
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
                    <Input
                      placeholder="US"
                      maxLength={2}
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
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
                    <Input
                      placeholder="10001"
                      disabled={isPending}
                      {...field}
                      value={field.value ?? ""}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </div>
        </div>

        {/* Website */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="website"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Website</FormLabel>
                <FormControl>
                  <Input
                    placeholder="https://example.com"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Form Actions */}
        <div className="flex gap-4 pt-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.push(CRM_ROUTES.CUSTOMERS)}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : isEditing ? "Update Customer" : "Create Customer"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save customer. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}