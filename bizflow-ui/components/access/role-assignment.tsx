"use client"

import { useState } from "react"
import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm, useWatch } from "react-hook-form"
import { UserPlus, X } from "lucide-react"
import { useAssignRole } from "@/features/access/hooks"
import { RoleAssignmentFormSchema } from "@/features/access/schemas"
import { getScopeTypeLabel } from "@/features/access/constants"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { ScopeType } from "@/features/access/types"

interface RoleAssignmentProps {
  roleId: string
  className?: string
  onAssign?: () => void
}

// z.input, not z.infer/z.output: zodResolver types the form around the
// pre-parse shape, where `scope_type` (which has .default()) is still
// optional. Using the output type causes a `ScopeType | undefined` vs
// `ScopeType` mismatch on the Resolver's generic.
type FormValues = z.input<typeof RoleAssignmentFormSchema>

export function RoleAssignment({ roleId, className, onAssign }: RoleAssignmentProps) {
  const [open, setOpen] = useState(false)
  const assignRole = useAssignRole()

  const form = useForm<FormValues>({
    resolver: zodResolver(RoleAssignmentFormSchema),
    defaultValues: {
      user_id: "",
      scope_type: ScopeType.ORGANIZATION,
      scope_id: null,
      expires_at: null,
    },
  })

  const scopeType = useWatch({
    control: form.control,
    name: "scope_type",
  })

  const onSubmit = async (values: FormValues) => {
    // role_id isn't a form field — it's injected here from props,
    // then validated/transformed against the full API schema.
    await assignRole.mutateAsync({ ...values, role_id: roleId })
    setOpen(false)
    form.reset()
    if (onAssign) onAssign()
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className={cn("gap-2", className)}>
          <UserPlus className="h-4 w-4" />
          Assign User
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Assign Role to User</DialogTitle>
          <DialogDescription>Assign this role to a user in your organization</DialogDescription>
        </DialogHeader>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <FormField
              control={form.control}
              name="user_id"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>User ID *</FormLabel>
                  <FormControl>
                    <Input placeholder="Enter user UUID" {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="scope_type"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Scope</FormLabel>
                  <Select onValueChange={field.onChange} defaultValue={field.value}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select scope" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value={ScopeType.ORGANIZATION}>Organization</SelectItem>
                      <SelectItem value={ScopeType.BRANCH}>Branch</SelectItem>
                      <SelectItem value={ScopeType.WAREHOUSE}>Warehouse</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            {scopeType && scopeType !== ScopeType.ORGANIZATION && (
              <FormField
                control={form.control}
                name="scope_id"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Scope ID *</FormLabel>
                    <FormControl>
                      <Input
                        placeholder={`Enter ${getScopeTypeLabel(scopeType)} UUID`}
                        {...field}
                        value={field.value ?? ""}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            )}

            <FormField
              control={form.control}
              name="expires_at"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Expires At</FormLabel>
                  <FormControl>
                    <Input
                      type="datetime-local"
                      {...field}
                      value={field.value ?? ""}
                    />
                  </FormControl>
                  <FormDescription>Optional expiration date</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                <X className="h-4 w-4 mr-2" />
                Cancel
              </Button>
              <Button type="submit" disabled={assignRole.isPending}>
                <UserPlus className="h-4 w-4 mr-2" />
                {assignRole.isPending ? "Assigning..." : "Assign Role"}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
