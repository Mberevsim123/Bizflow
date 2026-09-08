"use client"

import { useForm } from "react-hook-form"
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
import { Textarea } from "@/components/ui/textarea"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { inviteSchema, type InviteFormValues } from "@/features/organization/schemas"
import { useInviteMember } from "@/features/organization/hooks"
import { MEMBERSHIP_ROLES } from "@/features/organization/constants"
import { cn } from "@/lib/utils"

interface InviteFormProps {
  className?: string
  organizationId: string
  onSuccess?: () => void
}

export function InviteForm({ className, organizationId, onSuccess }: InviteFormProps) {
  const inviteMutation = useInviteMember()
  const isPending = inviteMutation.isPending

  const form = useForm<InviteFormValues>({
    resolver: zodResolver(inviteSchema as never) as never,
    defaultValues: {
      email: "",
      phone_number: "",
      role: "member",
      message: "",
    },
  })

  const onSubmit = (data: InviteFormValues) => {
    inviteMutation.mutate(
      { orgId: organizationId, data },
      { onSuccess }
    )
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className={cn("space-y-4", className)}>
        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Email (Optional)</FormLabel>
              <FormControl>
                <Input
                  placeholder="john@example.com"
                  type="email"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormDescription className="text-xs">
                Email or phone number is required
              </FormDescription>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="phone_number"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Phone Number (Optional)</FormLabel>
              <FormControl>
                <Input
                  placeholder="+1234567890"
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
          name="role"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Role *</FormLabel>
              {/* MEMBERSHIP_ROLES is a non-exhaustive suggestion list —
                  see its doc comment in constants.ts. inviteSchema's
                  role field accepts any non-empty string, so this
                  Select constrains the UI to common defaults without
                  the underlying form/schema rejecting an org-specific
                  role if this list is ever swapped for a dynamic one. */}
              <Select
                onValueChange={field.onChange}
                defaultValue={field.value}
                disabled={isPending}
              >
                <FormControl>
                  <SelectTrigger>
                    <SelectValue placeholder="Select role" />
                  </SelectTrigger>
                </FormControl>
                <SelectContent>
                  {MEMBERSHIP_ROLES.map((role) => (
                    <SelectItem key={role.value} value={role.value}>
                      {role.label}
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
          name="message"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Personal Message</FormLabel>
              <FormControl>
                <Textarea
                  placeholder="Welcome to the team! We're excited to have you."
                  className="min-h-[80px]"
                  disabled={isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <div className="flex gap-4 pt-2">
          <Button type="button" variant="outline" onClick={onSuccess} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending} loading={isPending}>
            Send Invitation
          </Button>
        </div>

        {inviteMutation.isError && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {inviteMutation.error?.message || "Failed to send invitation."}
          </div>
        )}

        {inviteMutation.isSuccess && (
          <div className="rounded-md bg-green-50 p-3 text-sm text-green-800 dark:bg-green-950/20 dark:text-green-400">
            {inviteMutation.data?.message || "Invitation sent successfully!"}
          </div>
        )}
      </form>
    </Form>
  )
}
