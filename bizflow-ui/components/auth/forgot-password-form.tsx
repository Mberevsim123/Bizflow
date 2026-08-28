"use client"

import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { forgotPasswordSchema, type ForgotPasswordFormValues } from "@/features/identity/schemas"
import { useForgotPassword } from "@/features/identity/hooks"
import { ROUTES } from "@/lib/constants"
import { cn } from "@/lib/utils"

interface ForgotPasswordFormProps {
  className?: string
}

export function ForgotPasswordForm({ className }: ForgotPasswordFormProps) {
  const forgotPasswordMutation = useForgotPassword()

  const form = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: {
      identifier: "",
    },
  })

  const onSubmit = (data: ForgotPasswordFormValues) => {
    forgotPasswordMutation.mutate(data)
  }

  if (forgotPasswordMutation.isSuccess) {
    return (
      <div className={cn("space-y-4 text-center", className)}>
        <div className="rounded-md bg-green-50 p-4 text-sm text-green-800 dark:bg-green-950/20 dark:text-green-400">
          <p>{forgotPasswordMutation.data?.message || "Password reset instructions sent!"}</p>
          <p className="mt-1 text-xs">
            Check your email or phone for the reset link.
          </p>
        </div>
        <Button variant="outline" asChild className="w-full">
          <Link href={ROUTES.LOGIN}>Return to Sign In</Link>
        </Button>
      </div>
    )
  }

  return (
    <Form {...form}>
      <form
        onSubmit={form.handleSubmit(onSubmit)}
        className={cn("space-y-4", className)}
      >
        <FormField
          control={form.control}
          name="identifier"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Email or Phone Number</FormLabel>
              <FormControl>
                <Input
                  placeholder="Enter your email or phone number"
                  type="text"
                  disabled={forgotPasswordMutation.isPending}
                  {...field}
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <Button
          type="submit"
          className="w-full"
          disabled={forgotPasswordMutation.isPending}
          loading={forgotPasswordMutation.isPending}
        >
          Send Reset Instructions
        </Button>

        {forgotPasswordMutation.isError && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {forgotPasswordMutation.error?.message || "Failed to send reset instructions."}
          </div>
        )}

        <div className="text-center text-sm text-muted-foreground">
          Remember your password?{" "}
          <Link href={ROUTES.LOGIN} className="text-primary hover:underline">
            Sign in
          </Link>
        </div>
      </form>
    </Form>
  )
}