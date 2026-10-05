"use client"

import { Sparkles } from "lucide-react"

import { EnterpriseSection } from "@/components/shared/enterprise-ui"
import type { AgentAnalysisResult } from "@/features/ai"

interface SalesAIAnalysisProps {
  title: string
  analysis: AgentAnalysisResult | null
}

function AnalysisColumn({ title, items }: { title: string; items: unknown }) {
  const normalizedItems = Array.isArray(items)
    ? items
        .map((item) => {
          if (typeof item === "string") return item
          if (item && typeof item === "object" && "label" in item && typeof item.label === "string") return item.label
          if (item && typeof item === "object" && "title" in item && typeof item.title === "string") return item.title
          return null
        })
        .filter((item): item is string => Boolean(item))
    : []

  return (
    <div>
      <h4 className="text-xs font-semibold uppercase tracking-normal text-muted-foreground">{title}</h4>
      {normalizedItems.length > 0 ? (
        <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
          {normalizedItems.map((item, index) => (
            <li key={`${title}-${index}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-2 text-sm text-muted-foreground">—</p>
      )}
    </div>
  )
}

export function SalesAIAnalysis({ title, analysis }: SalesAIAnalysisProps) {
  if (!analysis) return null

  return (
    <EnterpriseSection title={title} icon={Sparkles} className="border bg-background p-4">
      <div className="space-y-3">
        {analysis.summary && <p className="text-sm leading-6 text-muted-foreground">{analysis.summary}</p>}
        <div className="grid gap-3 md:grid-cols-3">
          <AnalysisColumn title="Signals" items={analysis.data.signals} />
          <AnalysisColumn title="Risks" items={analysis.data.risks} />
          <AnalysisColumn title="Next Actions" items={analysis.data.next_actions} />
        </div>
      </div>
    </EnterpriseSection>
  )
}
