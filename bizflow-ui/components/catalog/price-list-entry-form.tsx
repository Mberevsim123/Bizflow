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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createPriceListEntrySchema,
  updatePriceListEntrySchema,
  type CreatePriceListEntryFormValues,
  type UpdatePriceListEntryFormValues,
} from "@/features/catalog/schemas"
import { useCreatePriceListEntry, useUpdatePriceListEntry } from "@/features/catalog/hooks"
import type { PriceListEntry, Product, ProductVariant } from "@/features/catalog/types"
import { cn } from "@/lib/utils"

interface PriceListEntryFormProps {
  className?: string
  priceListId: string
  products?: Product[]
  variants?: ProductVariant[]
  initialData?: PriceListEntry
  selectedProductId?: string
  isEditing?: boolean
  onSuccess?: () => void
}

export function PriceListEntryForm({
  className,
  priceListId,
  products = [],
  variants = [],
  initialData,
  selectedProductId,
  isEditing = false,
  onSuccess,
}: PriceListEntryFormProps) {
  const createMutation = useCreatePriceListEntry(priceListId)
  const updateMutation = useUpdatePriceListEntry()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreatePriceListEntryFormValues | UpdatePriceListEntryFormValues>({
    resolver: zodResolver(isEditing ? updatePriceListEntrySchema : createPriceListEntrySchema),
    defaultValues: {
      product_id: initialData?.product_id || selectedProductId || "",
      variant_id: initialData?.variant_id || null,
      price: initialData?.price || 0,
      compare_at_price: initialData?.compare_at_price || undefined,
      cost_price: initialData?.cost_price || undefined,
      min_quantity: initialData?.min_quantity || 1,
      max_quantity: initialData?.max_quantity || null,
      is_active: initialData?.is_active !== undefined ? initialData.is_active : true,
      metadata: initialData?.metadata || {},
    },
  })

  const selectedProduct = products.find((p) => p.id === form.watch("product_id"))
  const availableVariants = variants.filter((v) => v.product_id === form.watch("product_id"))

  useEffect(() => {
    if (initialData) {
      form.reset({
        product_id: initialData.product_id,
        variant_id: initialData.variant_id || null,
        price: initialData.price,
        compare_at_price: initialData.compare_at_price || undefined,
        cost_price: initialData.cost_price || undefined,
        min_quantity: initialData.min_quantity || 1,
        max_quantity: initialData.max_quantity || null,
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreatePriceListEntryFormValues | UpdatePriceListEntryFormValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data: data as UpdatePriceListEntryFormValues },
        { onSuccess }
      )
    } else {
      createMutation.mutate(data as CreatePriceListEntryFormValues, { onSuccess })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-4", className)}>
        <FormField
          control={form.control}
          name="product_id"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Product *</FormLabel>
              <Select
                onValueChange={field.onChange}
                defaultValue={field.value}
                disabled={isPending || isEditing}
              >
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Select product" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
                  {products.map((product) => (
                    <SelectItem key={product.id} value={product.id}>
                      {product.name} ({product.sku})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />

        {availableVariants.length > 0 && (
          <FormField
            control={form.control}
            name="variant_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Variant (Optional)</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  value={field.value || undefined}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="All variants" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="">All variants</SelectItem>
                    {availableVariants.map((variant) => (
                      <SelectItem key={variant.id} value={variant.id}>
                        {variant.name} ({variant.sku})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="price"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Price *</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseFloat(e.target.value) || 0)}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="compare_at_price"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Compare at Price</FormLabel>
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

          <FormField
            control={form.control}
            name="min_quantity"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Min Quantity</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="1"
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 1)}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <FormField
          control={form.control}
          name="max_quantity"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Max Quantity</FormLabel>
              <FormControl>
                <Input
                  type="number"
                  placeholder="Unlimited"
                  disabled={isPending}
                  {...field}
                  onChange={(e) => field.onChange(parseInt(e.target.value, 10) || null)}
                />
              </FormControl>
              <FormDescription className="text-xs">
                Leave empty for no maximum
              </FormDescription>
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
                  Inactive price entries are not used for pricing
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
            {isEditing ? "Update Entry" : "Add to Price List"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save price list entry. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}