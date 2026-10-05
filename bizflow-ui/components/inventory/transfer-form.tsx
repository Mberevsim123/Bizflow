"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useFieldArray, useWatch } from "react-hook-form"
import { Save, X, Plus, Trash2, Sparkles } from "lucide-react"
import { mergeFormDraft, useAgentAction } from "@/features/ai"
import { validateInventoryTransferDraft } from "@/features/inventory/ai"
import { useCreateTransfer } from "@/features/inventory/hooks"
import { createTransferSchema, type CreateTransferFormValues } from "@/features/inventory/schemas"
import { Button } from "@/components/ui/button"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { useToast } from "@/hooks/use-toast"
import { cn } from "@/lib/utils"
import { ProductSelector, VariantSelector, WarehouseSelector } from "./entity-selectors"

interface TransferFormProps {
  className?: string
  onSuccess?: () => void
  onCancel?: () => void
}

export function TransferForm({ className, onSuccess, onCancel }: TransferFormProps) {
  const createTransfer = useCreateTransfer()
  const agentAction = useAgentAction()
  const { toast } = useToast()

  const form = useForm<CreateTransferFormValues>({
    resolver: zodResolver(createTransferSchema),
    defaultValues: {
      source_warehouse_id: "",
      destination_warehouse_id: "",
      description: null,
      expected_delivery_date: null,
      items: [{ product_id: "", quantity_requested: 1 }],
      metadata: null,
    },
  })

  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: "items",
  })
  const watchedItems = useWatch({ control: form.control, name: "items" }) || []

  const isLoading = createTransfer.isPending
  const isPreparingDraft = agentAction.isPending

  const onSubmit = (values: CreateTransferFormValues) => {
    createTransfer.mutate(values, {
      onSuccess: () => {
        onSuccess?.()
      },
    })
  }

  const addItem = () => {
    append({ product_id: "", quantity_requested: 1 })
  }

  const handlePrepareWithAI = async () => {
    const currentForm = form.getValues()
    const response = await agentAction.mutateAsync({
      context: {
        domain: "inventory",
        resource: "inventory_transfer",
        action: "prepare_transfer_draft",
        route: "/inventory/transfers/create",
        routeId: "inventory.transfers.create",
        formContext: currentForm as unknown as Record<string, unknown>,
      },
      input: {
        current_form: currentForm,
      },
      prompt:
        'Prepare a safe stock transfer form draft from the current form values. Do not invent warehouse, product, or variant IDs. Preserve existing user-entered values unless a blank field can be confidently completed. Return only JSON: {"status":"success","type":"form_draft","resource":"inventory_transfer","data":{}} with snake_case keys matching the transfer form schema.',
    })

    if (response.result.type !== "form_draft") {
      toast.error("Transfer draft unavailable", response.result.message || "The agent did not return a transfer draft.")
      return
    }

    const draft = validateInventoryTransferDraft(response.result.data)
    if (Object.keys(draft).length === 0) {
      toast.error("No valid draft changes", "The agent response did not contain fields that match the transfer form.")
      return
    }

    const merged = mergeFormDraft(
      currentForm as unknown as Record<string, unknown>,
      draft as Record<string, unknown>
    )
    form.reset(merged as unknown as CreateTransferFormValues)
    toast.success("Transfer draft applied")
  }

  return (
    <div className={cn("max-w-3xl space-y-4", className)}>
      <div className="flex justify-end">
        <Button type="button" variant="outline" size="sm" onClick={handlePrepareWithAI} disabled={isLoading || isPreparingDraft}>
          <Sparkles className="mr-2 h-4 w-4" />
          {isPreparingDraft ? "Preparing..." : "Prepare with AI"}
        </Button>
      </div>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="source_warehouse_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Source Warehouse *</FormLabel>
                    <FormControl>
                      <WarehouseSelector value={field.value} onChange={(value) => field.onChange(value || "")} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="destination_warehouse_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Destination Warehouse *</FormLabel>
                    <FormControl>
                      <WarehouseSelector value={field.value} onChange={(value) => field.onChange(value || "")} />
                    </FormControl>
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
                    <Textarea placeholder="Transfer description" className="min-h-[80px]" {...field} value={field.value || ""} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="expected_delivery_date"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Expected Delivery Date</FormLabel>
                  <FormControl>
                    <Input type="datetime-local" {...field} value={field.value || ""} />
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
                        name={`items.${index}.quantity_requested`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Quantity *</FormLabel>
                            <FormControl>
                              <Input
                                type="number"
                                placeholder="Quantity"
                                {...field}
                                onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                              />
                            </FormControl>
                            <FormMessage />
                          </FormItem>
                        )}
                      />

                      <FormField
                        control={form.control}
                        name={`items.${index}.unit_cost`}
                        render={({ field }) => (
                          <FormItem>
                            <FormLabel>Unit Cost</FormLabel>
                            <FormControl>
                              <Input
                                type="number"
                                step="0.01"
                                placeholder="Optional cost"
                                {...field}
                                value={field.value ?? ""}
                                onChange={(e) => field.onChange(e.target.value === "" ? null : parseFloat(e.target.value) || 0)}
                              />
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
            <Button type="button" variant="outline" onClick={onCancel} disabled={isLoading || isPreparingDraft}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading || isPreparingDraft}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? "Creating..." : "Create Transfer"}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
