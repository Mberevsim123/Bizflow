'use client';

import React from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  AIChatConsole,
  AIConfigManagement,
  AIUsageDashboard,
} from '@/components/ai';
import { MessageSquare, Settings, BarChart3 } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { AIProvider } from '@/features/ai/types';
import { AI_PROVIDERS, DEFAULT_AI_PROVIDER } from '@/features/ai/constants';

const TABS = [
  { value: 'chat', label: 'Assistant', icon: MessageSquare },
  { value: 'configs', label: 'Configs', icon: Settings },
  { value: 'usage', label: 'Usage', icon: BarChart3 },
] as const;

export default function AIPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const currentTab = searchParams.get('tab') || 'chat';
  const activeConversationId = searchParams.get('conversation_id') || undefined;

  const handleTabChange = (val: string) => {
    const params = new URLSearchParams(searchParams.toString());
    params.set('tab', val);
    router.push(`/ai?${params.toString()}`);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] bg-background">
      {/* ═══════════════════════════════════════════════════════════════
          Minimal Top Bar — no card bg, no heavy borders, just a hairline
          ═══════════════════════════════════════════════════════════════ */}
      <header className="h-12 shrink-0 border-b border-border/30 px-6 flex items-center justify-between">
        {/* Left: Clean text tabs with active underline */}
        <nav className="flex items-center h-full">
          {TABS.map((tab) => {
            const isActive = currentTab === tab.value;
            return (
              <button
                key={tab.value}
                onClick={() => handleTabChange(tab.value)}
                className={cn(
                  'relative h-full px-4 text-sm font-medium transition-colors',
                  'flex items-center gap-2 outline-none',
                  isActive
                    ? 'text-foreground'
                    : 'text-muted-foreground/70 hover:text-foreground/90'
                )}
              >
                <tab.icon className="h-4 w-4" />
                <span>{tab.label}</span>
                {isActive && (
                  <span className="absolute bottom-0 left-3 right-3 h-[2px] bg-primary rounded-full" />
                )}
              </button>
            );
          })}
        </nav>

        {/* Right: AI Provider — minimal, moved from console header */}
        <div className="flex items-center gap-3">
          <span className="text-[11px] font-medium text-muted-foreground/50 uppercase tracking-wider hidden sm:inline">
            Model
          </span>
          <Select defaultValue={DEFAULT_AI_PROVIDER}>
            <SelectTrigger className="h-8 w-44 text-xs font-medium bg-transparent border-border/40 hover:border-border/80 transition-colors">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {AI_PROVIDERS.map((p) => (
                <SelectItem key={p.value} value={p.value} className="text-xs">
                  {p.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </header>

      {/* ═══════════════════════════════════════════════════════════════
          Main Body — fills remaining height, no extra padding
          ═══════════════════════════════════════════════════════════════ */}
      <main className="flex-1 overflow-hidden relative">
        {currentTab === 'chat' && (
          <AIChatConsole initialConversationId={activeConversationId} />
        )}
        {currentTab === 'configs' && (
          <div className="h-full overflow-y-auto">
            <AIConfigManagement />
          </div>
        )}
        {currentTab === 'usage' && (
          <div className="h-full overflow-y-auto">
            <AIUsageDashboard />
          </div>
        )}
      </main>
    </div>
  );
}