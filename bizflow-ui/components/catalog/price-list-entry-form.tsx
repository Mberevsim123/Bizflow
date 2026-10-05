"use client"

import { useEffect } from "react"
import { useForm, useWatch } from "react-hook-form"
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createPriceListEntrySchema,
  type CreatePriceListEntryFormValues,
  type CreatePriceListEntrySubmitValues,
} from "@/features/catalog/schemas"
import { useCreatePriceListEntry, useUpdatePriceListEntry } from "@/features/catalog/hooks"
import type { PriceListEntry, Product, ProductVariant } from "@/features/catalog/types"
import { cn } from "@/lib/utils"

function decimalToNumber(value: PriceListEntry["price"] | null | undefined): number | undefined {
  if (value === null || value === undefined) return undefined
  const numberValue = typeof value === "number" ? value : Number(value)
  return Number.isFinite(numberValue) ? numberValue : undefined
}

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
  const updateMutation = useUpdatePriceListEntry(priceListId)
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreatePriceListEntryFormValues, unknown, CreatePriceListEntrySubmitValues>({
    resolver: zodResolver(createPriceListEntrySchema),
    defaultValues: {
      product_id: initialData?.product_id || selectedProductId || "",
      variant_id: initialData?.variant_id || null,
      price: decimalToNumber(initialData?.price) || 0,
      compare_at_price: decimalToNumber(initialData?.compare_at_price),
      cost_price: decimalToNumber(initialData?.cost_price),
      min_quantity: initialData?.min_quantity || 1,
      max_quantity: initialData?.max_quantity || null,
      is_active: initialData?.is_active !== undefined ? initialData.is_active : true,
      metadata: initialData?.metadata || {},
    },
  })

  const selectedProductIdValue = useWatch({
    control: form.control,
    name: "product_id",
  })
  const availableVariants = variants.filter((variant) => variant.product_id === selectedProductIdValue)

  useEffect(() => {
    if (initialData) {
      form.reset({
        product_id: initialData.product_id,
        variant_id: initialData.variant_id || null,
        price: decimalToNumber(initialData.price) || 0,
        compare_at_price: decimalToNumber(initialData.compare_at_price),
        cost_price: decimalToNumber(initialData.cost_price),
        min_quantity: initialData.min_quantity || 1,
        max_quantity: initialData.max_quantity || null,
        is_active: initialData.is_active !== undefined ? initialData.is_active : true,
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreatePriceListEntrySubmitValues) => {
    if (isEditing && initialData) {
      const updateData = {
        price: data.price,
        compare_at_price: data.compare_at_price,
        cost_price: data.cost_price,
        min_quantity: data.min_quantity,
        max_quantity: data.max_quantity,
        is_active: data.is_active,
        metadata: data.metadata,
      }
      updateMutation.mutate(
        { id: initialData.id, data: updateData },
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
          title="Product Scope"
          description="Select the product and optional variant this price entry applies to."
        >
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
                  onValueChange={(value) => field.onChange(value === "all" ? null : value)}
                  value={field.value || "all"}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="All variants" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="all">All variants</SelectItem>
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
        </EnterpriseSection>

        <EnterpriseSection
          title="Pricing Rules"
          description="Set selling price, comparison price, cost, quantity range, and activation."
        >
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
                  value={field.value ?? ""}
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
                  checked={field.value ?? false}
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
        </EnterpriseSection>

        <div className="flex flex-col-reverse gap-3 border-t pt-4 sm:flex-row sm:justify-end">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Entry" : "Add to Price List"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save price list entry. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
