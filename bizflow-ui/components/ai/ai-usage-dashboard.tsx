'use client';

import React from 'react';
import { useAIUsageSummary, useAIUsage } from '@/features/ai/hooks';
import { IAIUsageResponse, IAIUsageSummaryResponse } from '@/features/ai/types';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Activity, DollarSign, Cpu, Clock, Layers } from 'lucide-react';

export const AIUsageDashboard: React.FC = () => {
  const { data: summaryData, isLoading: isLoadingSummary } = useAIUsageSummary();
  const { data: usageLogsData, isLoading: isLoadingLogs } = useAIUsage({ page: 1, page_size: 10 });

  // Extract summary typed accurately to IAIUsageSummaryResponse
  const summary: IAIUsageSummaryResponse | undefined = summaryData?.data;

  // Extract logs array from APIResponse wrapper or pagination payload
  const rawLogs = usageLogsData?.data;
  const logs: IAIUsageResponse[] = Array.isArray(rawLogs)
    ? rawLogs
    : Array.isArray(rawLogs?.items)
    ? rawLogs.items
    : [];

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">AI Usage & Analytics</h1>
        <p className="text-sm text-muted-foreground">
          Monitor token consumption, provider cost estimations, and performance latency.
        </p>
      </div>

      {/* KPI Summary Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="border border-border/70 shadow-xs">
          <CardContent className="pt-6 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground">Total Tokens</p>
              <h3 className="text-2xl font-bold mt-1">
                {isLoadingSummary ? '...' : (summary?.total_tokens ?? 0).toLocaleString()}
              </h3>
            </div>
            <div className="h-10 w-10 rounded-xl bg-primary/10 flex items-center justify-center text-primary">
              <Cpu className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border border-border/70 shadow-xs">
          <CardContent className="pt-6 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground">Estimated Cost</p>
              <h3 className="text-2xl font-bold mt-1 text-emerald-600">
                ${isLoadingSummary ? '...' : (summary?.total_cost ?? 0).toFixed(4)}
              </h3>
            </div>
            <div className="h-10 w-10 rounded-xl bg-emerald-500/10 flex items-center justify-center text-emerald-600">
              <DollarSign className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border border-border/70 shadow-xs">
          <CardContent className="pt-6 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground">Total Requests</p>
              <h3 className="text-2xl font-bold mt-1">
                {isLoadingSummary ? '...' : (summary?.total_requests ?? 0).toLocaleString()}
              </h3>
            </div>
            <div className="h-10 w-10 rounded-xl bg-indigo-500/10 flex items-center justify-center text-indigo-500">
              <Activity className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        <Card className="border border-border/70 shadow-xs">
          <CardContent className="pt-6 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground">Avg Latency</p>
              <h3 className="text-2xl font-bold mt-1">
                {isLoadingSummary ? '...' : Math.round(summary?.avg_duration_ms ?? 0)} ms
              </h3>
            </div>
            <div className="h-10 w-10 rounded-xl bg-amber-500/10 flex items-center justify-center text-amber-500">
              <Clock className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Provider Distribution Metrics */}
      {summary?.by_provider && summary.by_provider.length > 0 && (
        <Card className="border border-border/70 shadow-xs">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Layers className="h-4 w-4 text-primary" /> Breakdown by Provider
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {summary.by_provider.map((p) => (
                <div
                  key={p.provider}
                  className="p-3 bg-muted/40 rounded-lg border border-border/40 space-y-1 font-mono text-xs"
                >
                  <div className="flex justify-between items-center font-bold text-foreground">
                    <span className="uppercase">{p.provider}</span>
                    <Badge variant="outline" className="text-[10px]">
                      {p.requests} reqs
                    </Badge>
                  </div>
                  <div className="flex justify-between text-muted-foreground">
                    <span>Tokens:</span>
                    <span className="text-foreground">{p.tokens?.toLocaleString() ?? 0}</span>
                  </div>
                  <div className="flex justify-between text-muted-foreground">
                    <span>Cost:</span>
                    <span className="text-emerald-600 font-semibold">
                      ${p.cost?.toFixed(4) ?? '0.0000'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Recent Usage Logs Table */}
      <Card className="border border-border/70 shadow-xs">
        <CardHeader>
          <CardTitle className="text-base">Recent Usage Logs</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoadingLogs ? (
            <div className="p-8 text-center text-xs text-muted-foreground animate-pulse">
              Loading usage telemetry...
            </div>
          ) : logs.length === 0 ? (
            <div className="p-8 text-center text-xs text-muted-foreground">
              No usage logs recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-border/60 bg-muted/40 text-muted-foreground font-mono">
                  <tr>
                    <th className="p-3">Provider</th>
                    <th className="p-3">Model</th>
                    <th className="p-3">Tokens (In / Out)</th>
                    <th className="p-3">Est. Cost</th>
                    <th className="p-3">Duration</th>
                    <th className="p-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40">
                  {logs.map((log) => (
                    <tr key={log.id} className="hover:bg-muted/30 transition-colors font-mono">
                      <td className="p-3 font-semibold uppercase text-foreground">{log.provider}</td>
                      <td className="p-3 text-muted-foreground">{log.model}</td>
                      <td className="p-3">
                        <span className="text-foreground">{log.input_tokens.toLocaleString()}</span>
                        <span className="text-muted-foreground"> / </span>
                        <span className="text-foreground">{log.output_tokens.toLocaleString()}</span>
                      </td>
                      <td className="p-3 text-emerald-600 font-medium">
                        ${log.estimated_cost ? log.estimated_cost.toFixed(6) : '0.000000'}
                      </td>
                      <td className="p-3 text-muted-foreground">
                        {log.duration_ms ? `${log.duration_ms} ms` : '-'}
                      </td>
                      <td className="p-3">
                        <Badge
                          variant={log.success ? 'default' : 'destructive'}
                          className="text-[10px] px-1.5 py-0 h-4 font-sans font-medium"
                        >
                          {log.success ? 'Success' : 'Failed'}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};