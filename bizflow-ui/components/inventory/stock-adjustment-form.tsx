"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Save, X } from "lucide-react"
import { useAdjustStock } from "@/features/inventory/hooks"
import { stockAdjustmentSchema, type StockAdjustmentFormValues } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { cn } from "@/lib/utils"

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

  const onSubmit = (values: StockAdjustmentFormValues) => {
    adjustStock.mutate(values, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  return (
    <Card className={cn("max-w-2xl", className)}>
      <CardHeader>
        <CardTitle>Adjust Stock</CardTitle>
        <CardDescription>Increase or decrease inventory for a product</CardDescription>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="warehouse_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Warehouse ID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Enter warehouse UUID" {...field} value={field.value || ""} />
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
                    <FormLabel>Product ID *</FormLabel>
                    <FormControl>
                      <Input placeholder="Enter product UUID" {...field} value={field.value || ""} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <FormField
              control={form.control}
              name="variant_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Variant ID</FormLabel>
                  <FormControl>
                    <Input placeholder="Enter variant UUID (optional)" {...field} value={field.value || ""} />
                  </FormControl>
                  <FormDescription>Leave empty for base product</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="quantity"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Quantity *</FormLabel>
                  <FormControl>
                    <Input
                      type="number"
                      placeholder="Positive for increase, negative for decrease"
                      {...field}
                      onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                    />
                  </FormControl>
                  <FormDescription>Positive value adds stock, negative removes stock</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="reason"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Reason *</FormLabel>
                  <FormControl>
                    <Textarea placeholder="Why is this adjustment being made?" className="min-h-[80px]" {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Adjusting..." : "Adjust Stock"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}