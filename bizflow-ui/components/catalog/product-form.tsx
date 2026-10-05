"use client"

import { useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { usePathname, useRouter } from "next/navigation"
import { Sparkles } from "lucide-react"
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
  createProductSchema,
  type CreateProductFormValues,
  type CreateProductSubmitValues,
} from "@/features/catalog/schemas"
import {
  buildProductAIDraftInput,
  validateProductAIDraft,
  type ProductAIDraft,
} from "@/features/catalog/ai"
import { useCreateProduct, useUpdateProduct } from "@/features/catalog/hooks"
import { CATALOG_ROUTES, PRODUCT_STATUSES, PRODUCT_TYPES, WEIGHT_UNITS } from "@/features/catalog/constants"
import type { Product, Category } from "@/features/catalog/types"
import { mergeFormDraft, useAgentAction } from "@/features/ai"
import { useToast } from "@/hooks"
import { cn } from "@/lib/utils"

interface ProductFormProps {
  className?: string
  initialData?: Product
  categories?: Category[]
  isEditing?: boolean
}

const optionalNumberValue = (value: number | null | undefined) => value ?? undefined
const parseOptionalNumber = (value: string, parser: (value: string) => number) => {
  if (value === "") return undefined

  const parsed = parser(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

export function ProductForm({
  className,
  initialData,
  categories = [],
  isEditing = false,
}: ProductFormProps) {
  const router = useRouter()
  const pathname = usePathname()
  const { toast } = useToast()
  const createMutation = useCreateProduct()
  const updateMutation = useUpdateProduct()
  const aiDraftMutation = useAgentAction()
  const isPending = createMutation.isPending || updateMutation.isPending
  const isGeneratingDraft = aiDraftMutation.isPending

  const form = useForm<CreateProductFormValues, unknown, CreateProductSubmitValues>({
    resolver: zodResolver(createProductSchema),
    defaultValues: {
      sku: initialData?.sku || "",
      name: initialData?.name || "",
      slug: initialData?.slug || "",
      category_id: initialData?.category_id || null,
      description: initialData?.description || "",
      short_description: initialData?.short_description || "",
      barcode: initialData?.barcode || "",
      product_type: initialData?.product_type || "physical",
      brand: initialData?.brand || "",
      manufacturer: initialData?.manufacturer || "",
      manufacturer_part_number: initialData?.manufacturer_part_number || "",
      gtin: initialData?.gtin || "",
      hs_code: initialData?.hs_code || "",
      country_of_origin: initialData?.country_of_origin || "",
      external_reference: initialData?.external_reference || "",
      status: initialData?.status || "draft",
      unit: initialData?.unit || "",
      weight: optionalNumberValue(initialData?.weight),
      weight_unit: initialData?.weight_unit || "",
      dimensions: initialData?.dimensions || {},
      is_taxable: initialData?.is_taxable !== undefined ? initialData.is_taxable : true,
      tax_rate: optionalNumberValue(initialData?.tax_rate),
      is_virtual: initialData?.is_virtual || false,
      is_track_inventory: initialData?.is_track_inventory !== undefined ? initialData.is_track_inventory : true,
      min_stock_level: optionalNumberValue(initialData?.min_stock_level),
      max_stock_level: optionalNumberValue(initialData?.max_stock_level),
      reorder_point: optionalNumberValue(initialData?.reorder_point),
      metadata: initialData?.metadata || {},
    },
  })

  useEffect(() => {
    if (initialData) {
      form.reset({
        sku: initialData.sku,
        name: initialData.name,
        slug: initialData.slug,
        category_id: initialData.category_id || null,
        description: initialData.description || "",
        short_description: initialData.short_description || "",
        barcode: initialData.barcode || "",
        product_type: initialData.product_type || "physical",
        brand: initialData.brand || "",
        manufacturer: initialData.manufacturer || "",
        manufacturer_part_number: initialData.manufacturer_part_number || "",
        gtin: initialData.gtin || "",
        hs_code: initialData.hs_code || "",
        country_of_origin: initialData.country_of_origin || "",
        external_reference: initialData.external_reference || "",
        status: initialData.status || "draft",
        unit: initialData.unit || "",
        weight: optionalNumberValue(initialData.weight),
        weight_unit: initialData.weight_unit || "",
        dimensions: initialData.dimensions || {},
        is_taxable: initialData.is_taxable !== undefined ? initialData.is_taxable : true,
        tax_rate: optionalNumberValue(initialData.tax_rate),
        is_virtual: initialData.is_virtual || false,
        is_track_inventory: initialData.is_track_inventory !== undefined ? initialData.is_track_inventory : true,
        min_stock_level: optionalNumberValue(initialData.min_stock_level),
        max_stock_level: optionalNumberValue(initialData.max_stock_level),
        reorder_point: optionalNumberValue(initialData.reorder_point),
        metadata: initialData.metadata || {},
      })
    }
  }, [initialData, form])

  const onSubmit = (data: CreateProductSubmitValues) => {
    if (isEditing && initialData) {
      updateMutation.mutate(
        { id: initialData.id, data },
        {
          onSuccess: () => {
            router.push(CATALOG_ROUTES.PRODUCT_DETAIL(initialData.id))
          },
        }
      )
    } else {
      createMutation.mutate(data)
    }
  }

  const applyProductDraft = (draft: ProductAIDraft) => {
    const currentValues = form.getValues()
    const mergedValues = mergeFormDraft(currentValues, draft)
    const changedFields = Object.keys(draft).filter((key) => {
      const field = key as keyof CreateProductFormValues
      return currentValues[field] !== mergedValues[field]
    })

    if (changedFields.length === 0) {
      toast.info("No empty fields to update", "AI returned a draft, but your current values were preserved.")
      return
    }

    for (const key of changedFields) {
      const field = key as keyof CreateProductFormValues
      form.setValue(field, mergedValues[field], {
        shouldDirty: true,
        shouldTouch: true,
        shouldValidate: true,
      })
    }

    toast.success("AI draft applied", `${changedFields.length} product field${changedFields.length === 1 ? "" : "s"} filled.`)
  }

  const handleGenerateWithAI = async () => {
    const formValues = form.getValues()

    if (!formValues.name?.trim()) {
      toast.error("Product name required", "Enter a product name before generating a draft.")
      form.setFocus("name")
      return
    }

    try {
      const response = await aiDraftMutation.mutateAsync({
        context: {
          domain: "catalog",
          resource: "product",
          action: "generate_create_draft",
          route: pathname,
          routeId: isEditing ? "catalog.products.detail" : "catalog.products.create",
          resourceId: initialData?.id,
          formContext: formValues as Record<string, unknown>,
        },
        input: buildProductAIDraftInput({
          formValues,
          categories,
        }),
        prompt: [
          "Generate a catalog product creation draft for the existing BizFlow product form.",
          "Return JSON only using this exact contract:",
          '{"status":"success","type":"form_draft","resource":"product","data":{...}}',
          "Use snake_case field names matching the form schema.",
          "Prefer draft status. Use an existing category_id only when it clearly matches the product.",
          "Do not invent IDs, prices, stock records, or unsupported fields.",
        ].join("\n"),
      })

      if (response.result.type !== "form_draft") {
        toast.error("AI draft unavailable", response.result.message || "The agent did not return a product form draft.")
        return
      }

      const draft = validateProductAIDraft(response.result.data)
      applyProductDraft(draft)
    } catch (error) {
      toast.error("AI generation failed", error)
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-6", className)}>
        {!isEditing && (
          <div className="flex flex-col gap-3 rounded-md border bg-muted/20 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-medium">Product draft assistance</p>
              <p className="text-xs text-muted-foreground">
                Enter a product name, then generate suggested catalog fields for review.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              onClick={handleGenerateWithAI}
              disabled={isPending || isGeneratingDraft}
              loading={isGeneratingDraft}
            >
              <Sparkles className="mr-2 h-4 w-4" />
              {isGeneratingDraft ? "Generating..." : "Generate with AI"}
            </Button>
          </div>
        )}

        <EnterpriseSection
          title="Core Identity"
          description="The product identifiers, taxonomy, status, and customer-facing descriptions used across BizFlow."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="sku"
            render={({ field }) => (
              <FormItem>
                <FormLabel>SKU *</FormLabel>
                <FormControl>
                  <Input placeholder="PRD-001" disabled={isPending} {...field} />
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
                <FormLabel>Product Name *</FormLabel>
                <FormControl>
                  <Input placeholder="Enter product name" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="slug"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Slug</FormLabel>
              <FormControl>
                <Input
                  placeholder="product-slug"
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

          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="category_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Category</FormLabel>
                <Select
                  onValueChange={(value) => field.onChange(value === "none" ? null : value)}
                  value={field.value || "none"}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select category" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem value="none">Uncategorized</SelectItem>
                    {categories.map((category) => (
                      <SelectItem key={category.id} value={category.id}>
                        {category.name}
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
            name="status"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Status</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select status" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {PRODUCT_STATUSES.map((status) => (
                      <SelectItem key={status.value} value={status.value}>
                        {status.label}
                      </SelectItem>
                    ))}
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
                  placeholder="Product description"
                  className="min-h-[100px]"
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
          name="short_description"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Short Description</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Brief product description"
                  className="min-h-[60px]"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />

          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="barcode"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Barcode</FormLabel>
                <FormControl>
                  <Input placeholder="123456789012" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="product_type"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Product Type</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select type" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {PRODUCT_TYPES.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        {type.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>
        </EnterpriseSection>

        <EnterpriseSection
          title="Classification & Compliance"
          description="Manufacturer, trade, taxation, and physical profile fields used by fulfillment and finance workflows."
        >
          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="brand"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Brand</FormLabel>
                <FormControl>
                  <Input placeholder="Brand" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="manufacturer"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Manufacturer</FormLabel>
                <FormControl>
                  <Input placeholder="Manufacturer" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            control={form.control}
            name="manufacturer_part_number"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Manufacturer Part Number</FormLabel>
                <FormControl>
                  <Input placeholder="MPN" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="gtin"
            render={({ field }) => (
              <FormItem>
                <FormLabel>GTIN</FormLabel>
                <FormControl>
                  <Input placeholder="00000000000000" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="unit"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Unit</FormLabel>
                <FormControl>
                  <Input placeholder="piece, kg, liter" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="hs_code"
            render={({ field }) => (
              <FormItem>
                <FormLabel>HS Code</FormLabel>
                <FormControl>
                  <Input placeholder="HS code" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="country_of_origin"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Country</FormLabel>
                <FormControl>
                  <Input placeholder="US" disabled={isPending} {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <FormField
          control={form.control}
          name="external_reference"
          render={({ field }) => (
            <FormItem>
              <FormLabel>External Reference</FormLabel>
              <FormControl>
                <Input placeholder="ERP/PIM reference" disabled={isPending} {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
          />

          <div className="grid gap-4 sm:grid-cols-3">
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
                    onChange={(e) =>
                      field.onChange(
                        parseOptionalNumber(e.target.value, parseFloat)
                      )
                    }
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="weight_unit"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Weight Unit</FormLabel>
                <Select
                  onValueChange={field.onChange}
                  defaultValue={field.value}
                  disabled={isPending}
                >
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Select unit" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    {WEIGHT_UNITS.map((unit) => (
                      <SelectItem key={unit.value} value={unit.value}>
                        {unit.label}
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
            name="tax_rate"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Tax Rate (%)</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) =>
                      field.onChange(
                        parseOptionalNumber(e.target.value, parseFloat)
                      )
                    }
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="is_taxable"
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
                  <FormLabel className="text-sm font-normal">Taxable</FormLabel>
                </div>
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="is_virtual"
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
                  <FormLabel className="text-sm font-normal">Virtual/Digital</FormLabel>
                </div>
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="is_track_inventory"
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
                  <FormLabel className="text-sm font-normal">Track Inventory</FormLabel>
                </div>
              </FormItem>
            )}
          />
          </div>
        </EnterpriseSection>

        <EnterpriseSection
          title="Inventory Policy"
          description="Stock thresholds used by inventory alerts, purchasing recommendations, and availability reporting."
        >
          <div className="grid gap-4 sm:grid-cols-3">
          <FormField
            control={form.control}
            name="min_stock_level"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Min Stock Level</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) =>
                      field.onChange(
                        parseOptionalNumber(e.target.value, (value) => parseInt(value, 10))
                      )
                    }
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="max_stock_level"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Max Stock Level</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) =>
                      field.onChange(
                        parseOptionalNumber(e.target.value, (value) => parseInt(value, 10))
                      )
                    }
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="reorder_point"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Reorder Point</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    placeholder="0"
                    disabled={isPending}
                    {...field}
                    value={field.value ?? ""}
                    onChange={(e) =>
                      field.onChange(
                        parseOptionalNumber(e.target.value, (value) => parseInt(value, 10))
                      )
                    }
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
          </div>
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
            {isEditing ? "Update Product" : "Create Product"}
          </Button>
        </div>

        {(createMutation.isError || updateMutation.isError) && (
          <div className="rounded-md border border-destructive/20 bg-destructive/5 p-3 text-sm text-destructive">
            {createMutation.error?.message ||
              updateMutation.error?.message ||
              "Failed to save product. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}
