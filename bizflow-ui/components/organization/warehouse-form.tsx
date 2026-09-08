"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, type Resolver } from "react-hook-form"
import { z } from "zod"
import { Save, WarehouseIcon, X } from "lucide-react"
import { useCreateWarehouse, useUpdateWarehouse, useBranches } from "@/features/organization/hooks"
import { WAREHOUSE_TYPES } from "@/features/organization/constants"
import {
  createWarehouseSchema,
  type CreateWarehouseFormValues,
  type UpdateWarehouseFormValues,
} from "@/features/organization/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Checkbox } from "@/components/ui/checkbox"
import { cn } from "@/lib/utils"
import type { Warehouse } from "@/features/organization/types"

const NO_BRANCH = "__none__"
const warehouseFormSchema = createWarehouseSchema.extend({
  is_active: z.boolean().default(true),
})
type WarehouseType = (typeof WAREHOUSE_TYPES)[number]["value"]

type FormValues = CreateWarehouseFormValues &
  UpdateWarehouseFormValues &
  z.infer<typeof warehouseFormSchema> & {
    type: WarehouseType
  }

interface WarehouseFormProps {
  organizationId: string
  initialData?: Warehouse
  mode: "create" | "edit"
  onSuccess?: () => void
  onCancel?: () => void
  className?: string
}

export function WarehouseForm({
  organizationId,
  initialData,
  mode,
  onSuccess,
  onCancel,
  className,
}: WarehouseFormProps) {
  const isEdit = mode === "edit"

  const createWarehouse = useCreateWarehouse()
  const updateWarehouse = useUpdateWarehouse()
  const { data: branchesData } = useBranches(organizationId)
  const branches = branchesData?.items || []
  const initialWarehouseType: WarehouseType = WAREHOUSE_TYPES.some((type) => type.value === initialData?.type)
    ? (initialData?.type as WarehouseType)
    : "physical"

  const form = useForm<FormValues, unknown, FormValues>({
    resolver: zodResolver(warehouseFormSchema) as Resolver<FormValues>,
    defaultValues: isEdit && initialData
      ? {
          name: initialData.name,
          code: initialData.code,
          branch_id: initialData.branch_id || "",
          type: initialWarehouseType,
          address_line1: initialData.address_line1 || "",
          address_line2: initialData.address_line2 || "",
          city: initialData.city || "",
          state: initialData.state || "",
          country: initialData.country || "",
          postal_code: initialData.postal_code || "",
          is_default: initialData.is_default || false,
          is_active: initialData.is_active ?? true,
          metadata_: initialData.metadata_ || {},
        }
      : {
          name: "",
          code: "",
          branch_id: "",
          type: "physical",
          address_line1: "",
          address_line2: "",
          city: "",
          state: "",
          country: "",
          postal_code: "",
          is_default: false,
          is_active: true,
          metadata_: {},
        },
  })

  const isLoading = createWarehouse.isPending || updateWarehouse.isPending

  const onSubmit = (values: FormValues) => {
    const payload = {
      ...values,
      branch_id: values.branch_id || undefined,
    }
    const mutation = isEdit && initialData
      ? updateWarehouse.mutateAsync({
          organizationId,
          warehouseId: initialData.id,
          data: payload,
        })
      : createWarehouse.mutateAsync({
          orgId: organizationId,
          data: payload,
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
            <WarehouseIcon className="h-5 w-5 text-muted-foreground" />
          </div>
          <CardTitle>{isEdit ? "Edit Warehouse" : "Create Warehouse"}</CardTitle>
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
                      <Input placeholder="Main Warehouse" {...field} disabled={isLoading} />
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
                        placeholder="Warehouse code"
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

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Type</FormLabel>
                    <Select onValueChange={field.onChange} value={field.value} disabled={isLoading}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select type" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {WAREHOUSE_TYPES.map((type) => (
                          <SelectItem key={type.value} value={type.value}>
                            {type.label}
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
                name="branch_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Branch</FormLabel>
                    <Select
                      onValueChange={(value) => field.onChange(value === NO_BRANCH ? "" : value)}
                      value={field.value || NO_BRANCH}
                      disabled={isLoading}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select branch (optional)" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value={NO_BRANCH}>None</SelectItem>
                        {branches.map((branch) => (
                          <SelectItem key={branch.id} value={branch.id}>
                            {branch.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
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

            <div className="flex gap-6">
              <FormField
                control={form.control}
                name="is_default"
                render={({ field }) => (
                  <FormItem className="flex items-center gap-2 space-y-0">
                    <FormControl>
                      <Checkbox checked={field.value} onCheckedChange={field.onChange} />
                    </FormControl>
                    <FormLabel className="cursor-pointer !mt-0">Default Warehouse</FormLabel>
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
