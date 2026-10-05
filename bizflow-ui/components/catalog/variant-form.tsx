"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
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
import { Checkbox } from "@/components/ui/checkbox"
import { EnterpriseSection } from "@/components/shared/enterprise-ui"
import {
  createVariantSchema,
  type CreateVariantFormValues,
  type CreateVariantSubmitValues,
} from "@/features/catalog/schemas"
import { useCreateVariant, useUpdateVariant } from "@/features/catalog/hooks"
import type { ProductVariant } from "@/features/catalog/types"
import { cn } from "@/lib/utils"

interface VariantFormProps {
  className?: string
  productId: string
  initialData?: ProductVariant
  isEditing?: boolean
  onSuccess?: () => void
}

const optionalNumberValue = (value: number | null | undefined) => value ?? undefined
const parseOptionalNumber = (value: string) => {
  if (value === "") return undefined

  const parsed = parseFloat(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

export function VariantForm({
  className,
  productId,
  initialData,
  isEditing = false,
  onSuccess,
}: VariantFormProps) {
  const createMutation = useCreateVariant(productId)
  const updateMutation = useUpdateVariant()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateVariantFormValues, unknown, CreateVariantSubmitValues>({
    resolver: zodResolver(createVariantSchema),
    defaultValues: {
      sku: initialData?.sku || "",
      name: initialData?.name || "",
      attributes: initialData?.attributes || {},
      price_adjustment: optionalNumberValue(initialData?.price_adjustment),
      cost_price: optionalNumberValue(initialData?.cost_price),
      weight: optionalNumberValue(initialData?.weight),
      image_url: initialData?.image_url || "",
      is_active: initialData?.is_active !== undefined ? initialData.is_active : true,
      metadata: initialData?.metadata || {},
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        sku: initialData.sku,
        name: initialData.name,
        attributes: initialData.attributes || {},
        price_adjustment: optionalNumberValue(initialData.price_adjustment),
        cost_price: optionalNumberValue(initialData.cost_price),
        weight: optionalNumberValue(initialData.weight),
        image_url: initialData.image_url || "",
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateVariantSubmitValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data },
        { onSuccess }
      )
    } else {
      createMutation.mutate(data, { onSuccess })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-4", className)}>
        <EnterpriseSection
          title="Variant Identity"
          description="Define the sellable option name, SKU, and structured variant attributes."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="sku"
            render={({ field }) => (
              <FormItem>
                <FormLabel>SKU *</FormLabel>
                <FormControl>
                  <Input placeholder="Variant SKU" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Variant Name *</FormLabel>
                <FormControl>
                  <Input placeholder="Variant name" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="attributes"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Attributes (JSON)</FormLabel>
              <FormControl>
                <Input
                  placeholder='{"color": "red", "size": "large"}'
                  disabled={isPending}
                  {...field}
                  value={typeof field.value === "string" ? field.value : JSON.stringify(field.value || {})}
                  onChange={(e) => {
                    try {
                      const parsed = JSON.parse(e.target.value)
                      field.onChange(parsed)
                    } catch {
                      field.onChange(e.target.value)
                    }
                  }}
                />
              </FormControl>
              <FormDescription className="text-xs">
                Enter attributes as valid JSON
              </FormDescription>
              <FormMessage />
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <EnterpriseSection
          title="Commercial & Physical Profile"
          description="Set pricing adjustments, cost, weight, imagery, and storefront availability."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="price_adjustment"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Price Adjustment</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => field.onChange(parseOptionalNumber(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="cost_price"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Cost Price</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => field.onChange(parseOptionalNumber(e.target.value))}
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
            name="weight"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Weight</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.001"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) => field.onChange(parseOptionalNumber(e.target.value))}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="image_url"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Image URL</FormLabel>
              <FormControl>
                <Input
                  placeholder="https://example.com/image.jpg"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />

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
                  Inactive variants are hidden from the storefront
                </FormDescription>
              </div>
            </FormItem>
          )}
          />
        </EnterpriseSection>

        <div className="flex flex-col-reverse gap-3 border-t pt-4 sm:flex-row sm:justify-end">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Variant" : "Create Variant"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save variant. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
