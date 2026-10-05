"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useWatch } from "react-hook-form"
import { Save, X } from "lucide-react"
import { useAdjustStock } from "@/features/inventory/hooks"
import { stockAdjustmentSchema, type StockAdjustmentFormValues } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { cn } from "@/lib/utils"
import { InventorySectionCard } from "./inventory-ui"
import { Package } from "lucide-react"
import { ProductSelector, VariantSelector, WarehouseSelector } from "./entity-selectors"

interface StockAdjustmentFormProps {
  className?: string
  defaultValues?: Partial<StockAdjustmentFormValues>
  onSuccess?: () => void
  onCancel?: () => void
}

export function StockAdjustmentForm({
  className,
  defaultValues,
  onSuccess,
  onCancel,
}: StockAdjustmentFormProps) {
  const adjustStock = useAdjustStock()

  const form = useForm<StockAdjustmentFormValues>({
    resolver: zodResolver(stockAdjustmentSchema),
    defaultValues: {
      warehouse_id: defaultValues?.warehouse_id || "",
      product_id: defaultValues?.product_id || "",
      variant_id: defaultValues?.variant_id || null,
      quantity: 0,
      reason: "",
      reference_type: null,
      reference_id: null,
      metadata: null,
    },
  })

  const isLoading = adjustStock.isPending
  const productId = useWatch({ control: form.control, name: "product_id" })

  const onSubmit = (values: StockAdjustmentFormValues) => {
    adjustStock.mutate(values, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  return (
    <div className={cn("max-w-3xl", className)}>
      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-5">
            <InventorySectionCard title="Stock Target" icon={Package}>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField
                  control={form.control}
                  name="warehouse_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Warehouse *</FormLabel>
                      <FormControl>
                        <WarehouseSelector value={field.value} onChange={(value) => field.onChange(value || "")} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="product_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Product *</FormLabel>
                      <FormControl>
                        <ProductSelector
                          value={field.value}
                          onChange={(value) => {
                            field.onChange(value || "")
                            form.setValue("variant_id", null)
                          }}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="variant_id"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Variant</FormLabel>
                      <FormControl>
                        <VariantSelector
                          productId={productId}
                          value={field.value}
                          onChange={field.onChange}
                        />
                      </FormControl>
                      <FormDescription>Leave empty for the base product.</FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="quantity"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Adjustment Quantity *</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          placeholder="Positive adds, negative removes"
                          {...field}
                          onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                        />
                      </FormControl>
                      <FormDescription>Use a positive value to add stock or a negative value to remove stock.</FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </InventorySectionCard>

            <InventorySectionCard title="Adjustment Reason" icon={Package}>
              <FormField
                control={form.control}
                name="reason"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Reason *</FormLabel>
                    <FormControl>
                      <Textarea placeholder="Why is this adjustment being made?" className="min-h-24" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </InventorySectionCard>
          </div>

          <div className="mt-6 flex justify-between border-t pt-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Adjusting..." : "Adjust Stock"}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
