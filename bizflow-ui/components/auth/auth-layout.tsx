"use client"

import Link from "next/link"
import {
  Building2,
  CheckCircle2,
  Boxes,
  TrendingUp,
  ShieldCheck,
  Bot,
  Sparkles,
  Zap,
} from "lucide-react"
import { cn } from "@/lib/utils"

interface AuthLayoutProps {
  children: React.ReactNode
  title: string
  subtitle?: string
  className?: string
  heroTagline?: string
}

const BIZFLOW_HIGHLIGHTS = [
  {
    title: "Multi-Tenant Operations",
    description: "Manage multiple organizations, branches, and warehouses under one roof.",
    icon: Building2,
  },
  {
    title: "Concurrency-Safe Inventory",
    description: "Real-time stock tracking with locking mechanisms to eliminate double-selling.",
    icon: Boxes,
  },
  {
    title: "End-to-End Commerce",
    description: "Unified CRM, Sales, Purchasing, and Financial workflows built for scale.",
    icon: TrendingUp,
  },
  {
    title: "Integrated AI Assistant",
    description: "Provider-independent AI insights for reporting and business intelligence.",
    icon: Bot,
  },
]

export function AuthLayout({
  children,
  title,
  subtitle,
  className,
  heroTagline = "The Production-Grade Platform for Modern Enterprise Operations.",
}: AuthLayoutProps) {
  return (
    <div className={cn("grid min-h-screen w-full lg:grid-cols-2", className)}>
      {/* ========================================================================
          Left Panel: BizFlow SaaS Branding & Feature Showcase (Desktop)
         ======================================================================== */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-zinc-950 p-10 text-white lg:flex xl:p-12">
        {/* Dynamic Background Ambient Glows */}
        <div className="absolute -left-20 -top-20 h-[500px] w-[500px] rounded-full bg-primary/25 blur-3xl" />
        <div className="absolute -bottom-20 -right-20 h-[500px] w-[500px] rounded-full bg-blue-600/20 blur-3xl" />
        <div className="absolute inset-0 bg-[radial-gradient(#ffffff_1px,transparent_1px)] [background-size:24px_24px] opacity-10" />

        {/* Brand Header */}
        <div className="relative z-10">
          <Link href="/" className="inline-flex items-center gap-3 group">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary shadow-lg shadow-primary/25 ring-1 ring-white/20 transition-transform duration-200 group-hover:scale-105">
              <Building2 className="h-6 w-6 text-primary-foreground" />
            </div>
            <div className="flex flex-col">
              <span className="text-2xl font-extrabold tracking-tight bg-gradient-to-r from-white via-zinc-200 to-zinc-400 bg-clip-text text-transparent">
                BizFlow
              </span>
              <span className="text-[10px] font-semibold tracking-wider text-primary uppercase">
                Enterprise SaaS Engine
              </span>
            </div>
          </Link>
        </div>

        {/* Hero Headline & Modules List */}
        <div className="relative z-10 my-auto max-w-lg space-y-8 py-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-3.5 py-1 text-xs font-semibold text-primary backdrop-blur-md">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Modular Monolith Architecture</span>
          </div>

          <h2 className="text-3xl font-extrabold tracking-tight leading-snug sm:text-4xl text-zinc-100">
            {heroTagline}
          </h2>

          <div className="grid gap-4">
            {BIZFLOW_HIGHLIGHTS.map((item, idx) => {
              const Icon = item.icon
              return (
                <div
                  key={idx}
                  className="flex items-start gap-3.5 rounded-xl border border-white/5 bg-white/[0.03] p-3.5 backdrop-blur-sm transition-all hover:border-white/10 hover:bg-white/[0.06]"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/15 text-primary">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-zinc-100">{item.title}</h3>
                    <p className="text-xs text-zinc-400 leading-relaxed mt-0.5">
                      {item.description}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Live Operational Metric Showcase Widget */}
        <div className="relative z-10 rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur-md shadow-2xl">
          <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-3">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
              </span>
              <span className="text-xs font-medium text-zinc-300">Live Engine Health</span>
            </div>
            <div className="flex items-center gap-1.5 text-[11px] text-zinc-400">
              <Zap className="h-3.5 w-3.5 text-amber-400" />
              <span>Async FastAPI + Redis Engine</span>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-lg bg-white/5 p-2.5">
              <span className="block text-lg font-bold text-white">99.99%</span>
              <span className="text-[10px] text-zinc-400 uppercase tracking-wider">Uptime</span>
            </div>
            <div className="rounded-lg bg-white/5 p-2.5">
              <span className="block text-lg font-bold text-emerald-400">&lt; 15ms</span>
              <span className="text-[10px] text-zinc-400 uppercase tracking-wider">Latency</span>
            </div>
            <div className="rounded-lg bg-white/5 p-2.5">
              <span className="block text-lg font-bold text-primary">ACID</span>
              <span className="text-[10px] text-zinc-400 uppercase tracking-wider">Safe Stock</span>
            </div>
          </div>
        </div>
      </div>

      {/* ========================================================================
          Right Panel: Form Area Container
         ======================================================================== */}
      <div className="relative flex flex-col justify-between bg-background p-6 sm:p-10 lg:p-12">
        {/* Mobile View Brand Banner */}
        <div className="flex items-center justify-between lg:hidden mb-8">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary">
              <Building2 className="h-5 w-5 text-primary-foreground" />
            </div>
            <div>
              <span className="text-xl font-bold tracking-tight text-foreground block leading-none">
                BizFlow
              </span>
              <span className="text-[9px] font-semibold tracking-wider text-muted-foreground uppercase">
                Business Management
              </span>
            </div>
          </Link>
        </div>

        {/* Center Main Form Wrapper */}
        <div className="my-auto mx-auto w-full max-w-md space-y-6">
          <div className="space-y-2 text-center lg:text-left">
            <h1 className="text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
              {title}
            </h1>
            {subtitle && (
              <p className="text-sm text-muted-foreground leading-relaxed">{subtitle}</p>
            )}
          </div>

          {/* Form Children Injected Here */}
          {children}
        </div>

        {/* Footer */}
        <div className="mt-8 pt-4 text-center text-xs text-muted-foreground border-t border-border/40">
          <p className="flex items-center justify-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-primary" />
            <span>Protected by JWT & Role-Based Access Control (RBAC).</span>
          </p>
        </div>
      </div>
    </div>
  )
}