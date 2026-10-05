"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useWatch } from "react-hook-form"
import { Save, X, Search, Shield } from "lucide-react"
import { useCreateRole, useUpdateRole, usePermissions } from "@/features/access/hooks"
import { RoleFormSchema, RoleCreateRequestSchema, RoleUpdateRequestSchema } from "@/features/access/schemas"
import { isSystemRole } from "@/lib/permission-helpers"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Switch } from "@/components/ui/switch"
import { Badge } from "@/components/ui/badge"
import { Checkbox } from "@/components/ui/checkbox"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"
import type { RoleDetail } from "@/features/access/types"

interface RoleFormProps {
  initialData?: RoleDetail
  mode: "create" | "edit"
  className?: string
}

// z.input (not z.infer/z.output): zodResolver types the form around the
// pre-parse shape. RoleFormSchema drives only the UI/resolver — the real
// create/update schemas are parsed explicitly in onSubmit, see below.
type FormValues = z.input<typeof RoleFormSchema>

export function RoleForm({ initialData, mode, className }: RoleFormProps) {
  const router = useRouter()
  const isEdit = mode === "edit"
  const isSystem = isEdit && initialData ? isSystemRole(initialData) : false

  const createRole = useCreateRole()
  const updateRole = useUpdateRole()

  const { data: permissionsData, isLoading: permissionsLoading } = usePermissions({ limit: 1000 })
  const allPermissions = permissionsData?.items || []

  const form = useForm<FormValues>({
    resolver: zodResolver(RoleFormSchema),
    defaultValues: isEdit
      ? {
          name: initialData?.name || "",
          description: initialData?.description || "",
          is_active: initialData?.is_active ?? true,
          permission_codes: initialData?.permissions?.map((p) => p.code) || [],
        }
      : {
          code: "",
          name: "",
          description: "",
          permission_codes: [],
        },
  })

  const [searchQuery, setSearchQuery] = useState("")
  const selectedPermissions =
    useWatch({
      control: form.control,
      name: "permission_codes",
    }) || []

  useEffect(() => {
    if (isEdit && initialData) {
      form.reset({
        name: initialData.name,
        description: initialData.description || "",
        is_active: initialData.is_active,
        permission_codes: initialData.permissions?.map((p) => p.code) || [],
      })
    }
  }, [initialData, isEdit, form])

  const filteredPermissions = allPermissions.filter((p) => {
    if (!searchQuery.trim()) return true
    const query = searchQuery.toLowerCase().trim()
    return p.code.toLowerCase().includes(query) || p.description?.toLowerCase().includes(query)
  })

  const groupedPermissions = filteredPermissions.reduce((acc, p) => {
    if (!acc[p.module]) acc[p.module] = []
    acc[p.module].push(p)
    return acc
  }, {} as Record<string, typeof allPermissions>)

  const togglePermission = (code: string) => {
    const next = new Set(selectedPermissions)
    if (next.has(code)) next.delete(code)
    else next.add(code)
    form.setValue("permission_codes", Array.from(next), {
      shouldDirty: true,
      shouldValidate: true,
    })
  }

  const onSubmit = async (values: FormValues) => {
    try {
      if (isEdit) {
        // Real update validation (including the "at least one field
        // provided" refine) runs here, against the actual backend-shape
        // schema — not the permissive form schema used for RHF wiring.
        const parsed = RoleUpdateRequestSchema.safeParse({
          name: values.name,
          description: values.description,
          is_active: values.is_active,
          permission_codes: selectedPermissions.length > 0 ? selectedPermissions : null,
        })

        if (!parsed.success) {
          parsed.error.issues.forEach((issue) => {
            const field = issue.path[0] as keyof FormValues
            if (field) form.setError(field, { message: issue.message })
          })
          return
        }

        await updateRole.mutateAsync({ id: initialData!.id, data: parsed.data })
      } else {
        // Real create validation + transform (lowercasing code, deduping
        // permission_codes) runs here. Using parsed.data below — not the
        // raw form values — is what actually applies that transform,
        // which was previously being computed by the resolver and
        // silently discarded.
        const parsed = RoleCreateRequestSchema.safeParse({
          code: values.code,
          name: values.name,
          description: values.description,
          permission_codes: selectedPermissions,
        })

        if (!parsed.success) {
          parsed.error.issues.forEach((issue) => {
            const field = issue.path[0] as keyof FormValues
            if (field) form.setError(field, { message: issue.message })
          })
          return
        }

        await createRole.mutateAsync(parsed.data)
      }
      router.push("/access/roles")
    } catch {
      // Error handled by mutation
    }
  }

  const isLoading = createRole.isPending || updateRole.isPending || permissionsLoading

  if (permissionsLoading) {
    return (
      <Card className={className}>
        <CardHeader>
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-4 w-72" />
        </CardHeader>
        <CardContent className="space-y-6">
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-32 w-full" />
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className={cn("max-w-4xl", className)}>
      <CardHeader>
        <CardTitle>{isEdit ? "Edit Role" : "Create Role"}</CardTitle>
        <CardDescription>
          {isEdit ? `Update role "${initialData?.name}"` : "Create a new organization role"}
        </CardDescription>
        {isSystem && (
          <div className="mt-2 flex items-center gap-2 rounded-md bg-muted p-3 text-sm">
            <Shield className="h-4 w-4" />
            System roles cannot be modified.
          </div>
        )}
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-6">
            {!isEdit && (
              <FormField
                control={form.control}
                name="code"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Role Code *</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="e.g., sales_manager"
                        {...field}
                        value={field.value ?? ""}
                        onChange={(e) => field.onChange(e.target.value.toLowerCase().trim())}
                      />
                    </FormControl>
                    <FormDescription>Unique identifier using lowercase, underscores, or hyphens</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Role Name *</FormLabel>
                  <FormControl>
                    <Input placeholder="e.g., Sales Manager" {...field} value={field.value ?? ""} disabled={isSystem} />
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
                      placeholder="Brief description of the role"
                      className="min-h-[80px]"
                      {...field}
                      value={field.value ?? ""}
                      disabled={isSystem}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {isEdit && (
              <FormField
                control={form.control}
                name="is_active"
                render={({ field }) => (
                  <FormItem className="flex items-center justify-between rounded-lg border p-4">
                    <div>
                      <FormLabel className="text-base">Active</FormLabel>
                      <FormDescription>Inactive roles cannot be assigned</FormDescription>
                    </div>
                    <FormControl>
                      <Switch checked={field.value ?? true} onCheckedChange={field.onChange} disabled={isSystem} />
                    </FormControl>
                  </FormItem>
                )}
              />
            )}

            <div className="space-y-4">
              <div>
                <h4 className="text-sm font-medium">Permissions</h4>
                <p className="text-sm text-muted-foreground">Select permissions for this role</p>
              </div>

              <div className="relative">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search permissions..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-8"
                  disabled={isSystem}
                />
              </div>

              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">
                  {selectedPermissions.length} of {allPermissions.length} selected
                </span>
                {selectedPermissions.length > 0 && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      form.setValue("permission_codes", [], {
                        shouldDirty: true,
                        shouldValidate: true,
                      })
                    }
                    disabled={isSystem}
                  >
                    Clear All
                  </Button>
                )}
              </div>

              <ScrollArea className="h-[350px] rounded-md border p-4">
                {Object.entries(groupedPermissions).map(([module, perms]) => (
                  <div key={module} className="mb-4">
                    <Badge variant="outline" className="mb-2">
                      {module}
                    </Badge>
                    <div className="ml-4 space-y-1">
                      {perms.map((p) => {
                        const isSelected = selectedPermissions.includes(p.code)
                        return (
                          <div
                            key={p.code}
                            className={cn(
                              "flex items-start gap-3 rounded-md p-2 transition-colors",
                              isSelected && "bg-accent"
                            )}
                          >
                            <Checkbox
                              checked={isSelected}
                              onCheckedChange={() => togglePermission(p.code)}
                              disabled={isSystem}
                              id={`perm-${p.code}`}
                            />
                            <div>
                              <label htmlFor={`perm-${p.code}`} className="text-sm cursor-pointer">
                                <code className="text-xs bg-muted px-1.5 py-0.5 rounded">{p.code}</code>
                              </label>
                              {p.description && (
                                <p className="text-xs text-muted-foreground">{p.description}</p>
                              )}
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                ))}
                {Object.keys(groupedPermissions).length === 0 && (
                  <div className="py-8 text-center text-muted-foreground">
                    {searchQuery ? "No permissions match" : "No permissions available"}
                  </div>
                )}
              </ScrollArea>
            </div>
          </CardContent>

          <CardFooter className="flex justify-between border-t px-6 py-4">
            <Button type="button" variant="outline" onClick={() => router.push("/access/roles")} disabled={isLoading}>
              <X className="h-4 w-4 mr-2" />
              Cancel
            </Button>
            {!isSystem && (
              <Button type="submit" disabled={isLoading}>
                <Save className="h-4 w-4 mr-2" />
                {isLoading ? (isEdit ? "Updating..." : "Creating...") : isEdit ? "Update" : "Create"}
              </Button>
            )}
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}
