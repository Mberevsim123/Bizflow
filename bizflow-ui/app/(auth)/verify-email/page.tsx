import type { Metadata } from "next"
import { Suspense } from "react"
import { Loader2 } from "lucide-react"

import { AuthLayout } from "@/components/auth/auth-layout"
import { VerifyEmailForm } from "@/components/auth/verify-email-form"

export const metadata: Metadata = {
  title: "Verify Email | BizFlow",
  description: "Verify your email address to activate your BizFlow account.",
}

export default function VerifyEmailPage() {
  return (
    <AuthLayout
      title="Verify Your Email"
      subtitle="Complete your registration by verifying your email address"
    >
      <Suspense
        fallback={
          <div className="flex flex-col items-center justify-center p-8 space-y-3 text-center">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-xs text-muted-foreground">Loading verification session...</p>
          </div>
        }
      >
        <VerifyEmailForm />
      </Suspense>
    </AuthLayout>
  )
}