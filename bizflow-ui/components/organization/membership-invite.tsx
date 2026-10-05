"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Send, X } from "lucide-react"
import { useInviteMember } from "@/features/organization/hooks"
import { useRoles } from "@/features/access/hooks"
import { usePermissions } from "@/hooks/use-permissions"
import { inviteSchema, type InviteFormValues } from "@/features/organization/schemas"
import { MEMBERSHIP_ROLES } from "@/features/organization/constants"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"

interface MembershipInviteProps {
  organizationId: string
  onSuccess?: () => void
  onCancel?: () => void
  className?: string
}

export function MembershipInvite({
  organizationId,
  onSuccess,
  onCancel,
  className,
}: MembershipInviteProps) {
  const inviteMember = useInviteMember()
  const { can } = usePermissions()
  const { data: rolesData } = useRoles(
    { include_system_roles: true, active_only: true, limit: 100 },
    { enabled: can("access.role.read") }
  )
  const roleOptions = rolesData?.items?.length
    ? rolesData.items.map((role) => ({ value: role.code, label: role.name }))
    : MEMBERSHIP_ROLES

  const form = useForm<InviteFormValues>({
    resolver: zodResolver(inviteSchema as never) as never,
    defaultValues: {
      email: "",
      phone_number: "",
      role: "member",
      message: "",
    },
  })

  const isLoading = inviteMember.isPending

  const onSubmit = async (values: InviteFormValues) => {
    try {
      await inviteMember.mutateAsync({
        orgId: organizationId,
        data: values,
      })
      onSuccess?.()
    } catch {
      // Error handled by mutation
    }
  }

  return (
    <Card className={cn("max-w-2xl", className)}>
      <CardHeader>
        <CardTitle>Invite Member</CardTitle>
      </CardHeader>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Email</FormLabel>
                    <FormControl>
                      <Input placeholder="user@example.com" {...field} />
                    </FormControl>
                    <FormDescription>Either email or phone is required</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="phone_number"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Phone Number</FormLabel>
                    <FormControl>
                      <Input placeholder="+1234567890" {...field} />
                    </FormControl>
                    <FormDescription>Either email or phone is required</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <FormField
              control={form.control}
              name="role"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Role</FormLabel>
                  <Select onValueChange={field.onChange} value={field.value}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select role" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      {roleOptions.map((role) => (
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
                  <FormLabel>Message (Optional)</FormLabel>
                  <FormControl>
                    <Textarea placeholder="Add a personal message..." className="min-h-[80px]" {...field} />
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
              <Send className="mr-2 h-4 w-4" />
              {isLoading ? "Sending..." : "Send Invitation"}
            </Button>
          </CardFooter>
        </form>
      </Form>
    </Card>
  )
}
