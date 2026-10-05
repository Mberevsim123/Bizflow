"use client"

import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useFieldArray, useWatch } from "react-hook-form"
import { Save, X, Plus, Trash2 } from "lucide-react"
import { useCreateCount } from "@/features/inventory/hooks"
import { createCountSchema } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { ProductSelector, VariantSelector, WarehouseSelector } from "./entity-selectors"

// z.input (not z.infer/z.output): zodResolver types the form around the
// pre-parse shape, where defaulted fields (count_type, items[].system_quantity)
// are still optional. A hand-written type that marks them required, like the
// previous version of this type did, breaks zodResolver's Resolver<...>
// generic and produces "Types of parameters ... are incompatible" errors.
type FormValues = z.input<typeof createCountSchema>

interface CountFormProps {
  className?: string
  onSuccess?: () => void
  onCancel?: () => void
}

export function CountForm({ className, onSuccess, onCancel }: CountFormProps) {
  const createCount = useCreateCount()

  const form = useForm<FormValues>({
    resolver: zodResolver(createCountSchema),
    defaultValues: {
      warehouse_id: "",
      count_type: "full",
      description: null,
      scheduled_date: null,
      items: [{ product_id: "", system_quantity: 0 }],
      metadata: null,
    },
  })

  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: "items",
  })
  const watchedItems = useWatch({ control: form.control, name: "items" }) || []

  const isLoading = createCount.isPending

  const onSubmit = (values: FormValues) => {
    // Re-parse through the real schema before mutating. zodResolver only
    // validates against FormValues (the input shape) — RHF hands onSubmit
    // that same pre-parse shape back, not the transformed/defaulted
    // output. Without this, count_type could be sent as undefined instead
    // of "full", and any item missing system_quantity would be sent as
    // undefined instead of defaulting to 0.
    const parsed = createCountSchema.safeParse(values)

    if (!parsed.success) {
      parsed.error.issues.forEach((issue) => {
        const path = issue.path.join(".") as keyof FormValues
        form.setError(path, { message: issue.message })
      })
      return
    }

    createCount.mutate(parsed.data, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  const addItem = () => {
    append({ product_id: "", system_quantity: 0 })
  }

  return (
    <div className={cn("max-w-3xl", className)}>
      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-6">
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
                name="count_type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Count Type</FormLabel>
                    <Select onValueChange={field.onChange} value={field.value ?? "full"}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select count type" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="full">Full Count</SelectItem>
                        <SelectItem value="partial">Partial Count</SelectItem>
                        <SelectItem value="cycle">Cycle Count</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Description</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Count description"
                      className="min-h-[80px]"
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
              name="scheduled_date"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Scheduled Date</FormLabel>
                  <FormControl>
                    <Input type="datetime-local" {...field} value={field.value ?? ""} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div>
              <div className="flex items-center justify-between mb-4">
                <h4 className="text-sm font-medium">Items *</h4>
                <Button type="button" variant="outline" size="sm" onClick={addItem}>
                  <Plus className="mr-2 h-4 w-4" />
                  Add Item
                </Button>
              </div>

              <div className="space-y-4">
                {fields.map((field, index) => (
                  <div key={field.id} className="relative rounded-lg border bg-muted/10 p-4">
                    <div className="grid gap-4 sm:grid-cols-2">
                      <FormField
                        control={form.control}
                        name={`items.${index}.product_id`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Product *</FormLabel>
                            <FormControl>
                              <ProductSelector
                                value={field.value}
                                onChange={(value) => {
                                  field.onChange(value || "")
                                  form.setValue(`items.${index}.variant_id`, null)
                                }}
                              />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name={`items.${index}.variant_id`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Variant</FormLabel>
                            <FormControl>
                              <VariantSelector
                                productId={watchedItems[index]?.product_id}
                                value={field.value}
                                onChange={field.onChange}
                              />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name={`items.${index}.system_quantity`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>System Quantity</FormLabel>
                            <FormControl>
                              <Input
                                type="number"
                                placeholder="Current system quantity"
                                {...field}
                                value={field.value ?? 0}
                                onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                              />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name={`items.${index}.notes`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Notes</FormLabel>
                            <FormControl>
                              <Input placeholder="Optional item notes" {...field} value={field.value ?? ""} />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />
                    </div>

                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="absolute right-2 top-2 text-destructive hover:text-destructive"
                      onClick={() => remove(index)}
                      disabled={fields.length === 1}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-6 flex justify-between border-t pt-4">
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Creating..." : "Create Count"}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
