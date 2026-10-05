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
import { Checkbox } from "@/components/ui/checkbox"
import { EnterpriseSection } from "@/components/shared/enterprise-ui"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createPriceListSchema,
  type CreatePriceListFormValues,
  type CreatePriceListSubmitValues,
} from "@/features/catalog/schemas"
import { useCreatePriceList, useUpdatePriceList } from "@/features/catalog/hooks"
import { CATALOG_ROUTES, CURRENCIES } from "@/features/catalog/constants"
import type { PriceList } from "@/features/catalog/types"
import { cn } from "@/lib/utils"

interface PriceListFormProps {
  className?: string
  initialData?: PriceList
  isEditing?: boolean
}

export function PriceListForm({
  className,
  initialData,
  isEditing = false,
}: PriceListFormProps) {
  const router = useRouter()
  const createMutation = useCreatePriceList()
  const updateMutation = useUpdatePriceList()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreatePriceListFormValues, unknown, CreatePriceListSubmitValues>({
    resolver: zodResolver(createPriceListSchema),
    defaultValues: {
      name: initialData?.name || "",
      slug: initialData?.slug || "",
      description: initialData?.description || "",
      is_default: initialData?.is_default || false,
      currency: initialData?.currency || "USD",
      tax_inclusive: initialData?.tax_inclusive || false,
      valid_from: initialData?.valid_from || "",
      valid_to: initialData?.valid_to || "",
      is_active: initialData?.is_active !== undefined ? initialData.is_active : true,
      metadata: initialData?.metadata || {},
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        name: initialData.name,
        slug: initialData.slug,
        description: initialData.description || "",
        is_default: initialData.is_default,
        currency: initialData.currency || "USD",
        tax_inclusive: initialData.tax_inclusive || false,
        valid_from: initialData.valid_from || "",
        valid_to: initialData.valid_to || "",
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreatePriceListSubmitValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data },
        {
          onSuccess: () => {
            router.push(CATALOG_ROUTES.PRICE_LIST_DETAIL(initialData.id))
          },
        }
      )
    } else {
      createMutation.mutate(data)
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        <EnterpriseSection
          title="Price List Identity"
          description="Define the price list name, URL identifier, and operating description."
        >
          <FormField
          control={form.control}
          name="name"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Price List Name *</FormLabel>
              <FormControl>
                <Input placeholder="Enter price list name" disabled={isPending} {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />

          <FormField
          control={form.control}
          name="slug"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Slug</FormLabel>
              <FormControl>
                <Input
                  placeholder="price-list-slug"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormDescription className="text-xs">
                URL-friendly identifier. If not provided, one will be generated.
              </FormDescription>
              <FormMessage />
            </FormItem>
          )}
          />

          <FormField
          control={form.control}
          name="description"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Description</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Describe the price list"
                  className="min-h-[80px]"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <EnterpriseSection
          title="Commercial Policy"
          description="Set currency, default behavior, tax treatment, validity window, and activation."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="currency"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Currency</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select currency" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {CURRENCIES.map((currency) => (
                      <SelectItem key={currency.value} value={currency.value}>
                        {currency.label}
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
            name="is_default"
            render={({ field }) => (
              <FormItem className="flex flex-row items-start gap-3 space-y-0 rounded-md border p-4">
                <FormControl>
                  <Checkbox
                    checked={field.value ?? false}
                    onCheckedChange={field.onChange}
                    disabled={isPending}
                  />
                </FormControl>
                <div className="space-y-1 leading-none">
                  <FormLabel className="text-sm font-normal">Default Price List</FormLabel>
                  <FormDescription className="text-xs">
                    This will be the default price list for products
                  </FormDescription>
                </div>
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="tax_inclusive"
          render={({ field }) => (
            <FormItem className="flex flex-row items-start gap-3 space-y-0 rounded-md border p-4">
              <FormControl>
                <Checkbox
                  checked={field.value ?? false}
                  onCheckedChange={field.onChange}
                  disabled={isPending}
                />
              </FormControl>
              <div className="space-y-1 leading-none">
                <FormLabel className="text-sm font-normal">Tax Inclusive</FormLabel>
                <FormDescription className="text-xs">
                  Prices include tax in the displayed amount
                </FormDescription>
              </div>
            </FormItem>
          )}
          />

          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="valid_from"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Valid From</FormLabel>
                <FormControl>
                  <Input
                    type="datetime-local"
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
            name="valid_to"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Valid To</FormLabel>
                <FormControl>
                  <Input
                    type="datetime-local"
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

          <FormField
          control={form.control}
          name="is_active"
          render={({ field }) => (
            <FormItem className="flex flex-row items-start gap-3 space-y-0 rounded-md border p-4">
              <FormControl>
                <Checkbox
                  checked={field.value ?? false}
                  onCheckedChange={field.onChange}
                  disabled={isPending}
                />
              </FormControl>
              <div className="space-y-1 leading-none">
                <FormLabel className="text-sm font-normal">Active</FormLabel>
                <FormDescription className="text-xs">
                  Inactive price lists are not used for pricing
                </FormDescription>
              </div>
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <div className="flex flex-col-reverse gap-3 border-t pt-4 sm:flex-row sm:justify-end">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Price List" : "Create Price List"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save price list. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
