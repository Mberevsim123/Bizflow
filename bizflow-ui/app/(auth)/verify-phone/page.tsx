import type { Metadata } from "next"
import { Suspense } from "react"
import { Loader2 } from "lucide-react"

import { AuthLayout } from "@/components/auth/auth-layout"
import { VerifyPhoneForm } from "@/components/auth/verify-phone-form"

export const metadata: Metadata = {
  title: "Verify Phone | BizFlow",
  description: "Enter your 6-digit verification code to activate your BizFlow account.",
}

export default function VerifyPhonePage() {
  return (
    <AuthLayout
      title="Verify Your Phone"
      subtitle="Enter the verification code sent to your mobile device"
    >
      <Suspense
        fallback={
          <div className="flex flex-col items-center justify-center p-8 space-y-3 text-center">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-xs text-muted-foreground">Preparing security code input...</p>
          </div>
        }
      >
        <VerifyPhoneForm />
      </Suspense>
    </AuthLayout>
  )
}