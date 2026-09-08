"use client"

import { useEffect, useRef, Suspense } from "react"
import { useSearchParams, useRouter } from "next/navigation"
import Link from "next/link"
import { Mail, CheckCircle2, AlertCircle, Loader2, ArrowRight } from "lucide-react"

import { Button } from "@/components/ui/button"
import { useVerifyEmail } from "@/features/identity/hooks"
import { ROUTES } from "@/lib/constants"
import { cn } from "@/lib/utils"

interface VerifyEmailFormProps {
  className?: string
}

function VerifyEmailContent({ className }: VerifyEmailFormProps) {
  const searchParams = useSearchParams()
  const router = useRouter()
  const hasAttemptedVerification = useRef(false)

  const token = searchParams.get("token")
  const email = searchParams.get("email")

  const verifyEmailMutation = useVerifyEmail()

  useEffect(() => {
    if (token && !hasAttemptedVerification.current) {
      hasAttemptedVerification.current = true
      verifyEmailMutation.mutate({ token })
    } else if (!token && !email) {
      router.push(ROUTES.LOGIN)
    }
  }, [token, email, router, verifyEmailMutation])

  // Loading State
  if (verifyEmailMutation.isPending) {
    return (
      <div className={cn("w-full max-w-md mx-auto text-center", className)}>
        <div className="rounded-2xl border border-border/50 bg-card/60 p-8 backdrop-blur-xl shadow-xl space-y-4">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-primary">
            <Loader2 className="h-7 w-7 animate-spin" />
          </div>
          <div className="space-y-1">
            <h3 className="text-xl font-bold text-foreground">Verifying Your Email</h3>
            <p className="text-xs text-muted-foreground">
              Please wait while we validate your verification token...
            </p>
          </div>
        </div>
      </div>
    )
  }

  // Success State
  if (verifyEmailMutation.isSuccess) {
    return (
      <div className={cn("w-full max-w-md mx-auto text-center", className)}>
        <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 p-8 backdrop-blur-xl shadow-xl space-y-5">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-500">
            <CheckCircle2 className="h-8 w-8" />
          </div>
          <div className="space-y-1">
            <h3 className="text-xl font-bold text-foreground">Email Verified!</h3>
            <p className="text-xs text-muted-foreground">
              Your email address has been verified. You can now access your account.
            </p>
          </div>
          <Button variant="default" asChild className="w-full font-semibold shadow-md">
            <Link href={ROUTES.LOGIN}>
              Sign In to BizFlow
              <ArrowRight className="ml-2 h-4 w-4" />
            </Link>
          </Button>
        </div>
      </div>
    )
  }

  // Error State
  if (verifyEmailMutation.isError) {
    return (
      <div className={cn("w-full max-w-md mx-auto text-center", className)}>
        <div className="rounded-2xl border border-destructive/20 bg-destructive/10 p-8 backdrop-blur-xl shadow-xl space-y-5">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-destructive/20 text-destructive">
            <AlertCircle className="h-8 w-8" />
          </div>
          <div className="space-y-1">
            <h3 className="text-xl font-bold text-foreground">Verification Failed</h3>
            <p className="text-xs text-muted-foreground">
              {verifyEmailMutation.error?.message || "The verification link is invalid or has expired."}
            </p>
          </div>
          <Button variant="outline" asChild className="w-full">
            <Link href={ROUTES.LOGIN}>Back to Sign In</Link>
          </Button>
        </div>
      </div>
    )
  }

  // Pending Instructions State (When link was sent, waiting for user to click in inbox)
  return (
    <div className={cn("w-full max-w-md mx-auto text-center", className)}>
      <div className="rounded-2xl border border-border/50 bg-card/60 p-8 backdrop-blur-xl shadow-xl space-y-6">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-primary">
          <Mail className="h-7 w-7" />
        </div>
        <div className="space-y-2">
          <h3 className="text-xl font-bold text-foreground">Check Your Inbox</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">
            {email ? (
              <>
                A verification link has been sent to <strong className="text-foreground">{email}</strong>. Please check your inbox and click the link to activate your account.
              </>
            ) : (
              "Please check your email address for the activation link."
            )}
          </p>
        </div>
        <Button variant="outline" asChild className="w-full">
          <Link href={ROUTES.LOGIN}>Back to Sign In</Link>
        </Button>
      </div>
    </div>
  )
}

export function VerifyEmailForm(props: VerifyEmailFormProps) {
  return (
    <Suspense
      fallback={
        <div className="flex justify-center p-8">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        </div>
      }
    >
      <VerifyEmailContent {...props} />
    </Suspense>
  )
}