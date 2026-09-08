"use client"

import { useState, useEffect, useRef, Suspense } from "react"
import { useForm, useWatch } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { useSearchParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  Smartphone,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ArrowRight,
  RotateCcw,
  ShieldCheck,
} from "lucide-react"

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
import { confirmPhoneSchema, type ConfirmPhoneFormValues } from "@/features/identity/schemas"
import { useSendPhoneVerification, useConfirmPhoneVerification } from "@/features/identity/hooks"
import { ROUTES } from "@/lib/constants"
import { cn } from "@/lib/utils"

interface VerifyPhoneFormProps {
  className?: string
}

function VerifyPhoneContent({ className }: VerifyPhoneFormProps) {
  const searchParams = useSearchParams()
  const router = useRouter()
  const [countdown, setCountdown] = useState(60)
  const hasSentInitialCode = useRef(false)

  const phone = searchParams.get("phone") || searchParams.get("phoneNumber") || ""

  const sendVerificationMutation = useSendPhoneVerification()
  const confirmVerificationMutation = useConfirmPhoneVerification()

  const form = useForm<ConfirmPhoneFormValues>({
    resolver: zodResolver(confirmPhoneSchema as never) as never,
    defaultValues: {
      phone_number: phone,
      code: "",
    },
  })
  const verificationCode = useWatch({ control: form.control, name: "code" }) || ""

  // Ensure form stays in sync if query param resolves late
  useEffect(() => {
    if (phone && form.getValues("phone_number") !== phone) {
      form.setValue("phone_number", phone)
    }
  }, [phone, form])

  // Trigger initial code sending ONCE
  useEffect(() => {
    if (!phone) {
      router.push(ROUTES.LOGIN)
      return
    }

    if (!hasSentInitialCode.current) {
      hasSentInitialCode.current = true
      sendVerificationMutation.mutate({ phone_number: phone })
    }
  }, [phone, router, sendVerificationMutation])

  // Countdown timer logic
  useEffect(() => {
    let timer: NodeJS.Timeout
    if (countdown > 0) {
      timer = setTimeout(() => setCountdown((prev) => prev - 1), 1000)
    }
    return () => clearTimeout(timer)
  }, [countdown])

  const handleResend = () => {
    if (countdown > 0) return
    setCountdown(60)
    sendVerificationMutation.mutate({ phone_number: phone })
  }

  const onSubmit = (data: ConfirmPhoneFormValues) => {
    confirmVerificationMutation.mutate(data)
  }

  // Handle single-field digit auto-fill/paste
  const handleCodeChange = (e: React.ChangeEvent<HTMLInputElement>, fieldChange: (v: string) => void) => {
    const rawVal = e.target.value.replace(/\D/g, "").slice(0, 6)
    fieldChange(rawVal)
  }

  if (confirmVerificationMutation.isSuccess) {
    return (
      <div className={cn("w-full max-w-md mx-auto text-center space-y-6", className)}>
        <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 p-8 backdrop-blur-xl shadow-xl space-y-4">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-500/20 text-emerald-500">
            <CheckCircle2 className="h-8 w-8" />
          </div>
          <div className="space-y-1">
            <h3 className="text-xl font-bold text-foreground">Phone Verified!</h3>
            <p className="text-xs text-muted-foreground">
              Your phone number <span className="font-semibold text-foreground">{phone}</span> has been successfully verified.
            </p>
          </div>
          <Button variant="default" asChild className="w-full font-semibold shadow-md">
            <Link href={ROUTES.DASHBOARD}>
              Continue to Dashboard
              <ArrowRight className="ml-2 h-4 w-4" />
            </Link>
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className={cn("w-full max-w-md mx-auto", className)}>
      <div className="relative rounded-2xl border border-border/50 bg-card/60 p-6 sm:p-8 backdrop-blur-xl shadow-xl space-y-6">
        {/* Header Header */}
        <div className="space-y-2 text-center sm:text-left">
          <div className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
            <Smartphone className="h-3.5 w-3.5" />
            <span>SMS Verification</span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-foreground">
            Enter Verification Code
          </h2>
          <p className="text-xs text-muted-foreground leading-relaxed">
            We sent a 6-digit code to <strong className="text-foreground">{phone || "your phone number"}</strong>.
          </p>
        </div>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5">
            <FormField
              control={form.control}
              name="code"
              render={({ field }) => (
                <FormItem>
                  <FormLabel className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Security Code
                  </FormLabel>
                  <FormControl>
                    <div className="relative">
                      <Input
                        placeholder="1 2 3 4 5 6"
                        type="text"
                        maxLength={6}
                        inputMode="numeric"
                        pattern="[0-9]*"
                        autoComplete="one-time-code"
                        className="text-center text-lg font-mono tracking-[0.5em] bg-background/50 focus-visible:ring-primary/40 h-12"
                        disabled={confirmVerificationMutation.isPending}
                        value={field.value}
                        onChange={(e) => handleCodeChange(e, field.onChange)}
                      />
                    </div>
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Error Notifications */}
            {sendVerificationMutation.isError && (
              <div className="flex items-center gap-2.5 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-xs text-destructive">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{sendVerificationMutation.error?.message || "Failed to send SMS code."}</span>
              </div>
            )}

            {confirmVerificationMutation.isError && (
              <div className="flex items-center gap-2.5 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-xs text-destructive">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{confirmVerificationMutation.error?.message || "Invalid or expired verification code."}</span>
              </div>
            )}

            {/* Verification Code Display in Dev Mode */}
            {sendVerificationMutation.data?.code && (
              <div className="rounded-lg border border-amber-500/20 bg-amber-500/10 p-2.5 text-center text-xs text-amber-500">
                Dev Mode OTP: <span className="font-mono font-bold tracking-widest">{sendVerificationMutation.data.code}</span>
              </div>
            )}

            {/* Submit Action */}
            <Button
              type="submit"
              className="w-full h-10 font-semibold shadow-md transition-all duration-200"
                      disabled={confirmVerificationMutation.isPending || verificationCode.length < 4}
            >
              {confirmVerificationMutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Verifying Code...
                </>
              ) : (
                <>
                  Verify Phone Number
                  <ShieldCheck className="ml-2 h-4 w-4" />
                </>
              )}
            </Button>

            {/* Resend Action */}
            <div className="pt-2 text-center">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="text-xs text-muted-foreground hover:text-foreground"
                onClick={handleResend}
                disabled={countdown > 0 || sendVerificationMutation.isPending}
              >
                {sendVerificationMutation.isPending ? (
                  <>
                    <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                    Sending Code...
                  </>
                ) : countdown === 0 ? (
                  <>
                    <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
                    Resend Code
                  </>
                ) : (
                  `Resend code in ${countdown}s`
                )}
              </Button>
            </div>
          </form>
        </Form>
      </div>
    </div>
  )
}

export function VerifyPhoneForm(props: VerifyPhoneFormProps) {
  return (
    <Suspense
      fallback={
        <div className="flex justify-center p-8">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        </div>
      }
    >
      <VerifyPhoneContent {...props} />
    </Suspense>
  )
}