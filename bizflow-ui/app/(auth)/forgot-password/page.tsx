import type { Metadata } from "next"
import { ForgotPasswordForm } from "@/components/auth/forgot-password-form"
import { AuthLayout } from "@/components/auth/auth-layout"

export const metadata: Metadata = {
  title: "Forgot Password | BizFlow",
  description: "Reset your BizFlow password",
}

export default function ForgotPasswordPage() {
  return (
    <AuthLayout
      title="Reset Password"
      subtitle="Enter your email or phone to receive reset instructions"
    >
      <ForgotPasswordForm />
    </AuthLayout>
  )
}