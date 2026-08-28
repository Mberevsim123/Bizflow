import type { Metadata } from "next"
import { RegisterForm } from "@/components/auth/register-form"
import { AuthLayout } from "@/components/auth/auth-layout"

export const metadata: Metadata = {
  title: "Create Account | BizFlow",
  description: "Create your BizFlow account",
}

export default function RegisterPage() {
  return (
    <AuthLayout
      title="Create an account"
      subtitle="Start your free trial today"
    >
      <RegisterForm />
    </AuthLayout>
  )
}