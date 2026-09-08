"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, type Resolver } from "react-hook-form"
import { z } from "zod"
import { GitBranch, Save, X } from "lucide-react"
import { useCreateBranch, useUpdateBranch } from "@/features/organization/hooks"
import {
  createBranchSchema,
  type CreateBranchFormValues,
  type UpdateBranchFormValues,
} from "@/features/organization/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Checkbox } from "@/components/ui/checkbox"
import { cn } from "@/lib/utils"
import type { Branch } from "@/features/organization/types"

const branchFormSchema = createBranchSchema.extend({
  is_active: z.boolean().default(true),
})

type FormValues = CreateBranchFormValues & UpdateBranchFormValues & z.infer<typeof branchFormSchema>

interface BranchFormProps {
  organizationId: string
  initialData?: Branch
  mode: "create" | "edit"
  onSuccess?: () => void
  onCancel?: () => void
  className?: string
}

export function BranchForm({
  organizationId,
  initialData,
  mode,
  onSuccess,
  onCancel,
  className,
}: BranchFormProps) {
  const isEdit = mode === "edit"

  const createBranch = useCreateBranch()
  const updateBranch = useUpdateBranch()

  const form = useForm<FormValues, unknown, FormValues>({
    resolver: zodResolver(branchFormSchema) as Resolver<FormValues>,
    defaultValues: isEdit && initialData
      ? {
          name: initialData.name,
          code: initialData.code,
          address_line1: initialData.address_line1 || "",
          address_line2: initialData.address_line2 || "",
          city: initialData.city || "",
          state: initialData.state || "",
          country: initialData.country || "",
          postal_code: initialData.postal_code || "",
          phone_number: initialData.phone_number || "",
          email: initialData.email || "",
          is_headquarters: initialData.is_headquarters || false,
          is_active: initialData.is_active ?? true,
          metadata_: initialData.metadata_ || {},
        }
      : {
          name: "",
          code: "",
          address_line1: "",
          address_line2: "",
          city: "",
          state: "",
          country: "",
          postal_code: "",
          phone_number: "",
          email: "",
          is_headquarters: false,
          is_active: true,
          metadata_: {},
        },
  })

  const isLoading = createBranch.isPending || updateBranch.isPending

  const onSubmit = (values: FormValues) => {
    const mutation = isEdit && initialData
      ? updateBranch.mutateAsync({
          organizationId,
          branchId: initialData.id,
          data: values,
        })
      : createBranch.mutateAsync({
          orgId: organizationId,
          data: values,
        })

    mutation.then(() => {
      onSuccess?.()
    }).catch(() => {
      // Error handled by mutation
    })
  }

  return (
    <Card className={cn("max-w-3xl", className)}>
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-md border bg-muted">
            <GitBranch className="h-5 w-5 text-muted-foreground" />
          </div>
          <CardTitle>{isEdit ? "Edit Branch" : "Create Branch"}</CardTitle>
        </div>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="name"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Name *</FormLabel>
                    <FormControl>
                      <Input placeholder="Lagos Headquarters" {...field} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="code"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Code *</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="Branch code"
                        {...field}
                        disabled={isLoading}
                        onChange={(e) => field.onChange(e.target.value.toUpperCase())}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <FormField
              control={form.control}
              name="address_line1"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Address Line 1</FormLabel>
                  <FormControl>
                    <Input placeholder="Street address" {...field} disabled={isLoading} />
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
                    <Input placeholder="Apartment, suite, etc." {...field} disabled={isLoading} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="city"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>City</FormLabel>
                    <FormControl>
                      <Input placeholder="City" {...field} disabled={isLoading} />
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
                    <FormLabel>State / Province</FormLabel>
                    <FormControl>
                      <Input placeholder="State" {...field} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="country"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Country Code</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="US"
                        {...field}
                        disabled={isLoading}
                        onChange={(e) => field.onChange(e.target.value.toUpperCase())}
                        maxLength={2}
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
                      <Input placeholder="Postal code" {...field} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="phone_number"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Phone Number</FormLabel>
                    <FormControl>
                      <Input placeholder="+1234567890" {...field} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Email</FormLabel>
                    <FormControl>
                      <Input placeholder="branch@example.com" {...field} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="flex gap-6">
              <FormField
                control={form.control}
                name="is_headquarters"
                render={({ field }) => (
                  <FormItem className="flex items-center gap-2 space-y-0">
                    <FormControl>
                      <Checkbox checked={field.value} onCheckedChange={field.onChange} />
                    </FormControl>
                    <FormLabel className="cursor-pointer !mt-0">Headquarters</FormLabel>
                  </FormItem>
                )}
              />

              {isEdit && (
                <FormField
                  control={form.control}
                  name="is_active"
                  render={({ field }) => (
                    <FormItem className="flex items-center gap-2 space-y-0">
                      <FormControl>
                        <Checkbox checked={field.value} onCheckedChange={field.onChange} />
                      </FormControl>
                      <FormLabel className="cursor-pointer !mt-0">Active</FormLabel>
                    </FormItem>
                  )}
                />
              )}
            </div>
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? (isEdit ? "Updating..." : "Creating...") : isEdit ? "Update" : "Create"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}
