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
import {
  createVariantSchema,
  updateVariantSchema,
  type CreateVariantFormValues,
  type UpdateVariantFormValues,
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

  const form = useForm<CreateVariantFormValues | UpdateVariantFormValues>({
    resolver: zodResolver(isEditing ? updateVariantSchema : createVariantSchema),
    defaultValues: {
      sku: initialData?.sku || "",
      name: initialData?.name || "",
      attributes: initialData?.attributes || {},
      price_adjustment: initialData?.price_adjustment || undefined,
      cost_price: initialData?.cost_price || undefined,
      stock_quantity: initialData?.stock_quantity || 0,
      reserved_quantity: initialData?.reserved_quantity || 0,
      low_stock_threshold: initialData?.low_stock_threshold || undefined,
      weight: initialData?.weight || undefined,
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
        price_adjustment: initialData.price_adjustment || undefined,
        cost_price: initialData.cost_price || undefined,
        stock_quantity: initialData.stock_quantity || 0,
        reserved_quantity: initialData.reserved_quantity || 0,
        low_stock_threshold: initialData.low_stock_threshold || undefined,
        weight: initialData.weight || undefined,
        image_url: initialData.image_url || "",
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateVariantFormValues | UpdateVariantFormValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data: data as UpdateVariantFormValues },
        { onSuccess }
      )
    } else {
      createMutation.mutate(data as CreateVariantFormValues, { onSuccess })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-4", className)}>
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
                    onChange={(e) => field.onChange(parseFloat(e.target.value) || undefined)}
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
                    onChange={(e) => field.onChange(parseFloat(e.target.value) || undefined)}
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
            name="stock_quantity"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Stock Quantity</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="reserved_quantity"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Reserved Quantity</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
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
            name="low_stock_threshold"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Low Stock Threshold</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || undefined)}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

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
                    onChange={(e) => field.onChange(parseFloat(e.target.value) || undefined)}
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
                  checked={field.value}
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

        <div className="flex gap-4 pt-2">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Variant" : "Create Variant"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save variant. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}