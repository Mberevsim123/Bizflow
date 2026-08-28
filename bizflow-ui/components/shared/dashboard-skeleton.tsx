import { Skeleton } from "@/components/ui/skeleton"

export function DashboardSkeleton() {
  return (
    <div className="space-y-6 p-4 md:p-6">
      {/* Header — mirrors h1 (36px, .text-page-title) + secondary subtitle (13px) */}
      <div>
        <Skeleton className="h-9 w-48" />
        <Skeleton className="mt-2 h-[18px] w-64" />
      </div>

      {/* KPI Cards — label (.text-meta, 12px) / stat value (.text-stat, 32px) / helper (.text-meta, 12px) */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="rounded-lg border bg-card p-6 shadow-sm">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="mt-3 h-8 w-20" />
            <Skeleton className="mt-2 h-3 w-32" />
          </div>
        ))}
      </div>

      {/* Charts — card title mirrors h4/.text-subsection-title-adjacent (18px) */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border bg-card p-6 shadow-sm">
          <Skeleton className="h-[18px] w-32" />
          <Skeleton className="mt-4 h-48 w-full" />
        </div>
        <div className="rounded-lg border bg-card p-6 shadow-sm">
          <Skeleton className="h-[18px] w-32" />
          <Skeleton className="mt-4 h-48 w-full" />
        </div>
      </div>
    </div>
  )
}