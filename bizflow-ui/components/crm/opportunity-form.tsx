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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  createOpportunitySchema,
  updateOpportunitySchema,
  type CreateOpportunityFormValues,
  type UpdateOpportunityFormValues,
} from "@/features/crm/schemas"
import { useCreateOpportunity, useUpdateOpportunity } from "@/features/crm/hooks"
import { OPPORTUNITY_STAGES, CRM_ROUTES } from "@/features/crm/constants"
import type { Opportunity } from "@/features/crm/types"
import { cn } from "@/lib/utils"
import { useOrganizationStore } from "@/stores"

interface OpportunityFormProps {
  className?: string
  initialData?: Opportunity
  customers?: Array<{ id: string; display_name: string }>
  isEditing?: boolean
}

export function OpportunityForm({
  className,
  initialData,
  customers = [],
  isEditing = false,
}: OpportunityFormProps) {
  const router = useRouter()
  const { currentOrganization } = useOrganizationStore()
  const createMutation = useCreateOpportunity()
  const updateMutation = useUpdateOpportunity()
  const isPending = createMutation.isPending || updateMutation.isPending

  const form = useForm<CreateOpportunityFormValues | UpdateOpportunityFormValues>({
    resolver: zodResolver(isEditing ? updateOpportunitySchema : createOpportunitySchema),
    defaultValues: {
      name: initialData?.name || "",
      description: initialData?.description || "",
      customer_id: initialData?.customer_id || undefined,
      assigned_to: initialData?.assigned_to || undefined,
      stage: initialData?.stage || "prospecting",
      value: initialData?.value || undefined,
      probability: initialData?.probability || 0,
      expected_close_date: initialData?.expected_close_date || "",
      metadata: initialData?.metadata || {},
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        name: initialData.name,
        description: initialData.description || "",
        customer_id: initialData.customer_id || undefined,
        assigned_to: initialData.assigned_to || undefined,
        stage: initialData.stage || "prospecting",
        value: initialData.value || undefined,
        probability: initialData.probability || 0,
        expected_close_date: initialData.expected_close_date || "",
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateOpportunityFormValues | UpdateOpportunityFormValues) => {
    const submitData = {
      ...data,
      organization_id: currentOrganization?.id,
    }

    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data: submitData as UpdateOpportunityFormValues },
        {
          onSuccess: () => {
            router.push(`${CRM_ROUTES.OPPORTUNITIES}/${initialData.id}`)
          },
        }
      )
    } else {
      createMutation.mutate(submitData as CreateOpportunityFormValues, {
        onSuccess: (result) => {
          router.push(`${CRM_ROUTES.OPPORTUNITIES}/${result.id}`)
        },
      })
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {/* Basic Information */}
        <FormField
          control={form.control}
          name="name"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Opportunity Name *</FormLabel>
              <FormControl>
                <Input placeholder="Enter opportunity name" disabled={isPending} {...field} />
              </FormControl>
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
                  placeholder="Describe the opportunity"
                  className="min-h-[80px]"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        {/* Customer & Assignment */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="customer_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Customer</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  value={field.value || undefined}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select customer" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="">None</SelectItem>
                    {customers.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.display_name}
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
            name="assigned_to"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Assigned To</FormLabel>
                <FormControl>
                  <Input placeholder="User ID" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Stage & Value */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="stage"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Pipeline Stage</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select stage" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {OPPORTUNITY_STAGES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>
                        {s.label}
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
            name="value"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Opportunity Value</FormLabel>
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

        {/* Probability & Expected Close */}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="probability"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Probability (%)</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    min={0}
                    max={100}
                    disabled={isPending}
                    {...field}
                    onChange={(e) => field.onChange(parseInt(e.target.value, 10) || 0)}
                  />
                </FormControl>
                <FormDescription className="text-xs">
                  How likely is this to close? (0-100%)
                </FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="expected_close_date"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Expected Close Date</FormLabel>
                <FormControl>
                  <Input
                    type="datetime-local"
                    disabled={isPending}
                    value={field.value || ""}
                    onChange={field.onChange}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <div className="flex gap-4 pt-2">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            {isEditing ? "Update Opportunity" : "Create Opportunity"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save opportunity. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}