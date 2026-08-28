"use client"

import { useState, useEffect } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { useSearchParams, useRouter } from "next/navigation"
import Link from "next/link"
import { Eye, EyeOff } from "lucide-react"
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
import { resetPasswordSchema, type ResetPasswordFormValues } from "@/features/identity/schemas"
import { useResetPassword } from "@/features/identity/hooks"
import { ROUTES } from "@/lib/constants"
import { cn } from "@/lib/utils"

interface ResetPasswordFormProps {
  className?: string
}

export function ResetPasswordForm({ className }: ResetPasswordFormProps) {
  const searchParams = useSearchParams()
  const router = useRouter()
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const resetPasswordMutation = useResetPassword()

  const token = searchParams.get("token")

  const form = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: {
      token: token || "",
      new_password: "",
      confirm_password: "",
    },
  })

  useEffect(() => {
    if (!token) {
      router.push(ROUTES.FORGOT_PASSWORD)
    }
  }, [token, router])

  const onSubmit = (data: ResetPasswordFormValues) => {
    resetPasswordMutation.mutate(data)
  }

  if (resetPasswordMutation.isSuccess) {
    return (
      <div className={cn("space-y-4 text-center", className)}>
        <div className="rounded-md bg-green-50 p-4 text-sm text-green-800 dark:bg-green-950/20 dark:text-green-400">
          <p>Password reset successful!</p>
          <p className="mt-1 text-xs">You can now sign in with your new password.</p>
        </div>
        <Button variant="default" asChild className="w-full">
          <Link href={ROUTES.LOGIN}>Sign In</Link>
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
        <input type="hidden" {...form.register("token")} />

        <FormField
          control={form.control}
          name="new_password"
          render={({ field }) => (
            <FormItem>
              <FormLabel>New Password</FormLabel>
              <FormControl>
                <div className="relative">
                  <Input
                    placeholder="Enter new password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    disabled={resetPasswordMutation.isPending}
                    {...field}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="absolute right-1 top-1/2 h-8 w-8 -translate-y-1/2"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="confirm_password"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Confirm New Password</FormLabel>
              <FormControl>
                <div className="relative">
                  <Input
                    placeholder="Confirm new password"
                    type={showConfirmPassword ? "text" : "password"}
                    autoComplete="new-password"
                    disabled={resetPasswordMutation.isPending}
                    {...field}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="absolute right-1 top-1/2 h-8 w-8 -translate-y-1/2"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  >
                    {showConfirmPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <Button
          type="submit"
          className="w-full"
          disabled={resetPasswordMutation.isPending}
          loading={resetPasswordMutation.isPending}
        >
          Reset Password
        </Button>

        {resetPasswordMutation.isError && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {resetPasswordMutation.error?.message || "Failed to reset password. Please try again."}
          </div>
        )}
      </form>
    </Form>
  )
}