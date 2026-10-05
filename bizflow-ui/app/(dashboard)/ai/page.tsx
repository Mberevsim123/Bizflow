
"use client";

import {
  useCallback,
  useMemo,
  useState,
} from "react";

import {
  useRouter,
  useSearchParams,
} from "next/navigation";

import {
  BarChart3,
  Bot,
  Menu,
  MessageSquare,
  ShieldCheck,
  Settings,
} from "lucide-react";

import {
  AIChatConsole,
  AIAgentDirectory,
  AIApprovalQueue,
  AIConfigManagement,
  AIUsageDashboard,
} from "@/components/ai";

import { Button } from "@/components/ui/button";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import type { AIProvider } from "@/features/ai/types";

import {
  AI_PROVIDERS,
  DEFAULT_AI_PROVIDER,
} from "@/features/ai/constants";
import { decodeAIContext } from "@/features/ai/context";

import { cn } from "@/lib/utils";

// =============================================================================
// Workspace tabs
// =============================================================================

const TABS = [
  {
    value: "chat",
    label: "Assistant",
    icon: MessageSquare,
  },
  {
    value: "agents",
    label: "Agents",
    icon: Bot,
  },
  {
    value: "configs",
    label: "Configs",
    icon: Settings,
  },
  {
    value: "approvals",
    label: "Approvals",
    icon: ShieldCheck,
  },
  {
    value: "usage",
    label: "Usage",
    icon: BarChart3,
  },
] as const;

type AITab =
  (typeof TABS)[number]["value"];

function isAITab(
  value: string | null
): value is AITab {
  return TABS.some(
    (tab) =>
      tab.value === value
  );
}

// =============================================================================
// Page
// =============================================================================

export default function AIPage() {
  const router = useRouter();

  const searchParams =
    useSearchParams();

  const tabParam =
    searchParams.get("tab");

  const currentTab: AITab =
    isAITab(tabParam)
      ? tabParam
      : "chat";

  const activeConversationId =
    searchParams.get(
      "conversation_id"
    ) ?? undefined;

  const initialContext =
    useMemo(
      () =>
        decodeAIContext(
          searchParams.get(
            "context"
          )
        ),
      [searchParams]
    );

  const [
    provider,
    setProvider,
  ] =
    useState<AIProvider>(
      DEFAULT_AI_PROVIDER
    );

  const [
    mobileChatSidebarOpen,
    setMobileChatSidebarOpen,
  ] =
    useState(false);

  // ===========================================================================
  // Search parameter utilities
  // ===========================================================================

  const createSearchParams =
    useCallback(
      (
        updates: Record<
          string,
          string | null
        >
      ) => {
        const params =
          new URLSearchParams(
            searchParams.toString()
          );

        for (
          const [
            key,
            value,
          ] of Object.entries(
            updates
          )
        ) {
          if (
            value === null
          ) {
            params.delete(
              key
            );

            continue;
          }

          params.set(
            key,
            value
          );
        }

        return params;
      },
      [searchParams]
    );

  // ===========================================================================
  // Workspace navigation
  // ===========================================================================

  /**
   * Changing workspace tabs is explicit navigation and should therefore create
   * a browser-history entry.
   */
  const handleTabChange =
    useCallback(
      (
        tab: AITab
      ) => {
        if (
          tab ===
          currentTab
        ) {
          return;
        }

        if (tab !== "chat") {
          setMobileChatSidebarOpen(
            false
          );
        }

        const params =
          createSearchParams({
            tab,
          });

        const query =
          params.toString();

        router.push(
          query
            ? `/ai?${query}`
            : "/ai"
        );
      },
      [
        createSearchParams,
        currentTab,
        router,
      ]
    );

  /**
   * Conversation selection represents state inside the Assistant workspace.
   *
   * Use `replace` rather than `push` so streamed conversation establishment,
   * new-chat actions and sidebar selections do not flood browser history.
   */
  const handleConversationChange =
    useCallback(
      (
        conversationId?:
          string
      ) => {
        const nextConversationId =
          conversationId ??
          null;

        const currentConversationId =
          activeConversationId ??
          null;

        if (
          nextConversationId ===
          currentConversationId
        ) {
          return;
        }

        const params =
          createSearchParams({
            tab: "chat",

            conversation_id:
              nextConversationId,
          });

        const query =
          params.toString();

        router.replace(
          query
            ? `/ai?${query}`
            : "/ai",
          {
            scroll: false,
          }
        );
      },
      [
        activeConversationId,
        createSearchParams,
        router,
      ]
    );

  const handleProviderChange =
    useCallback(
      (
        nextProvider:
          string
      ) => {
        setProvider(
          nextProvider as AIProvider
        );
      },
      []
    );

  // ===========================================================================
  // Render
  // ===========================================================================

  return (
    <section className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden">
      {/* ------------------------------------------------------------------ */}
      {/* Workspace toolbar                                                   */}
      {/* ------------------------------------------------------------------ */}

      <div className="flex shrink-0 items-center justify-between gap-3 pb-3">
        <nav
          aria-label="AI workspace"
          className={cn(
            "flex min-w-0 items-center gap-1 overflow-x-auto",
            "[-ms-overflow-style:none]",
            "[scrollbar-width:none]",
            "[&::-webkit-scrollbar]:hidden"
          )}
        >
          {TABS.map(
            (tab) => {
              const isActive =
                currentTab ===
                tab.value;

              const Icon =
                tab.icon;

              return (
                <button
                  key={
                    tab.value
                  }
                  type="button"
                  onClick={() =>
                    handleTabChange(
                      tab.value
                    )
                  }
                  aria-current={
                    isActive
                      ? "page"
                      : undefined
                  }
                  className={cn(
                    "inline-flex h-9 shrink-0 items-center gap-2 rounded-lg px-3",
                    "text-sm font-medium outline-none transition-colors",
                    "focus-visible:ring-2 focus-visible:ring-ring",
                    "focus-visible:ring-offset-2 focus-visible:ring-offset-background",
                    isActive
                      ? "bg-muted text-foreground"
                      : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                  )}
                >
                  <Icon className="h-4 w-4 shrink-0" />

                  <span className="hidden sm:inline">
                    {
                      tab.label
                    }
                  </span>
                </button>
              );
            }
          )}
        </nav>

        {currentTab ===
          "chat" && (
          <div className="flex shrink-0 items-center gap-2">
            {/* Mobile conversation history */}
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Open conversation history"
              onClick={() =>
                setMobileChatSidebarOpen(
                  true
                )
              }
              className="h-8 w-8 shrink-0 rounded-lg md:hidden"
            >
              <Menu className="h-4 w-4" />
            </Button>

            {/* AI provider */}
            <Select
              value={
                provider
              }
              onValueChange={
                handleProviderChange
              }
            >
              <SelectTrigger
                aria-label="AI provider"
                className={cn(
                  "h-8 w-32 shrink-0 rounded-lg",
                  "border-border/50 bg-transparent text-xs font-medium shadow-none",
                  "transition-colors hover:border-border",
                  "focus:ring-1 focus:ring-ring",
                  "sm:w-40"
                )}
              >
                <SelectValue />
              </SelectTrigger>

              <SelectContent align="end">
                {AI_PROVIDERS.map(
                  (
                    providerOption
                  ) => (
                    <SelectItem
                      key={
                        providerOption.value
                      }
                      value={
                        providerOption.value
                      }
                      className="text-xs"
                    >
                      {
                        providerOption.label
                      }
                    </SelectItem>
                  )
                )}
              </SelectContent>
            </Select>
          </div>
        )}
      </div>

      {/* ------------------------------------------------------------------ */}
      {/* Workspace content                                                   */}
      {/* ------------------------------------------------------------------ */}

      <div className="relative min-h-0 min-w-0 flex-1 overflow-hidden">
        {currentTab ===
          "chat" && (
          <div className="h-full min-h-0 min-w-0 overflow-hidden">
            <AIChatConsole
              initialConversationId={
                activeConversationId
              }
              provider={
                provider
              }
              mobileSidebarOpen={
                mobileChatSidebarOpen
              }
              onMobileSidebarChange={
                setMobileChatSidebarOpen
              }
              onConversationChange={
                handleConversationChange
              }
              initialContext={
                initialContext
              }
            />
          </div>
        )}

        {currentTab ===
          "agents" && (
          <AIAgentDirectory />
        )}

        {currentTab ===
          "configs" && (
          <div className="h-full min-h-0 overflow-y-auto overscroll-contain">
            <AIConfigManagement />
          </div>
        )}

        {currentTab ===
          "approvals" && (
          <div className="h-full min-h-0 overflow-y-auto overscroll-contain">
            <AIApprovalQueue />
          </div>
        )}

        {currentTab ===
          "usage" && (
          <div className="h-full min-h-0 overflow-y-auto overscroll-contain">
            <AIUsageDashboard />
          </div>
        )}
      </div>
    </section>
  );
}
