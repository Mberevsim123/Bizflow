"use client"

import { useRouter } from "next/navigation"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, type Resolver } from "react-hook-form"
import { Save, X, Building2 } from "lucide-react"
import { useCreateOrganization, useUpdateOrganization } from "@/features/organization/hooks"
import { ORGANIZATION_ROUTES } from "@/features/organization/constants"
import {
  createOrganizationSchema,
  updateOrganizationSchema,
  type CreateOrganizationFormValues,
  type UpdateOrganizationFormValues,
} from "@/features/organization/schemas"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { cn } from "@/lib/utils"
import type { Organization } from "@/features/organization/types"

type FormValues = CreateOrganizationFormValues & UpdateOrganizationFormValues

interface OrganizationFormProps {
  initialData?: Organization
  mode: "create" | "edit"
  className?: string
}

export function OrganizationForm({ initialData, mode, className }: OrganizationFormProps) {
  const router = useRouter()
  const isEdit = mode === "edit"

  const createOrg = useCreateOrganization()
  const updateOrg = useUpdateOrganization()
  const form = useForm<FormValues, unknown, FormValues>({
    resolver: (
      isEdit
        ? zodResolver(updateOrganizationSchema)
        : zodResolver(createOrganizationSchema)
    ) as Resolver<FormValues>,
    defaultValues: isEdit
      ? {
          name: initialData?.name || "",
          logo_url: initialData?.logo_url || "",
          description: initialData?.description || "",
        }
      : {
          name: "",
          slug: "",
          description: "",
        },
  })

  const isLoading = createOrg.isPending || updateOrg.isPending

  const onSubmit = async (values: FormValues) => {
    try {
      if (isEdit && initialData) {
        const updateData = {
          name: values.name,
          description: values.description,
          logo_url: values.logo_url,
        }

        await updateOrg.mutateAsync({
          id: initialData.id,
          data: updateData,
        })
        router.push(ORGANIZATION_ROUTES.DETAIL(initialData.id))
      } else {
        if (!values.name) {
          form.setError("name", { message: "Organization name is required" })
          return
        }
        const result = await createOrg.mutateAsync({
          name: values.name,
          slug: values.slug,
          description: values.description,
        })
        router.push(ORGANIZATION_ROUTES.DETAIL(result.id))
      }
    } catch {
      // Error handled by mutation
    }
  }

  const handleCancel = () => {
    if (isEdit && initialData) {
      router.push(ORGANIZATION_ROUTES.DETAIL(initialData.id))
    } else {
      router.push(ORGANIZATION_ROUTES.LIST)
    }
  }

  return (
    <Card className={cn("max-w-3xl", className)}>
      <CardHeader>
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md border bg-muted">
            <Building2 className="h-5 w-5 text-muted-foreground" />
          </div>
          <div className="space-y-1">
            <CardTitle>{isEdit ? "Edit Organization" : "Create Organization"}</CardTitle>
            <CardDescription>
              {isEdit ? "Update the legal and display details for this organization." : "Create a tenant workspace for teams, operations, and records."}
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Organization Name {!isEdit && "*"}</FormLabel>
                  <FormControl>
                    <Input placeholder="Acme Trading Ltd" {...field} value={field.value || ""} disabled={isLoading} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {!isEdit && (
              <FormField
                control={form.control}
                name="slug"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Slug</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="e.g., acme-inc (auto-generated if empty)"
                        {...field}
                        value={field.value || ""}
                        disabled={isLoading}
                        onChange={(e) => field.onChange(e.target.value.toLowerCase().replace(/\s+/g, "-"))}
                      />
                    </FormControl>
                    <FormDescription>URL-friendly identifier</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            {isEdit && (
              <FormField
                control={form.control}
                name="logo_url"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Logo URL</FormLabel>
                    <FormControl>
                      <Input placeholder="https://example.com/logo.png" {...field} value={field.value || ""} disabled={isLoading} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Description</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Brief description of your organization"
                      className="min-h-[100px]"
                      {...field}
                      value={field.value || ""}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={handleCancel} disabled={isLoading}>
              <X className="mr-2 h-4 w-4" />
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isLoading ? (isEdit ? "Updating..." : "Creating...") : isEdit ? "Update" : "Create"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}
