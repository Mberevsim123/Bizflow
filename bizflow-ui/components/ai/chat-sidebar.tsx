"use client";

import {
  useMemo,
  useState,
} from "react";

import {
  Plus,
  Search,
  X,
} from "lucide-react";

import type { IConversation } from "@/features/ai/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

import { ConversationList } from "./conversation-list";

interface ChatSidebarProps {
  conversations: IConversation[];
  activeId?: string;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onArchive: (id: string) => void;
  onRestore?: (id: string) => void;
  onDelete: (id: string) => void;
  includeArchived: boolean;
  setIncludeArchived: (value: boolean) => void;
  isLoading?: boolean;
}

/**
 * Produces a runtime-safe, unique conversation collection.
 *
 * The TypeScript contract says every conversation has a string ID, but API,
 * cache, optimistic-state, or merge defects can still violate that invariant
 * at runtime. React list keys require unique, stable values.
 *
 * The most recently encountered record wins so an authoritative active
 * conversation can replace an older cached copy with the same ID.
 */
function normalizeConversations(
  conversations: IConversation[]
): IConversation[] {
  const conversationsById =
    new Map<string, IConversation>();

  for (const conversation of conversations) {
    const id =
      typeof conversation?.id === "string"
        ? conversation.id.trim()
        : "";

    if (!id) {
      if (
        process.env.NODE_ENV !==
        "production"
      ) {
        console.warn(
          "[ChatSidebar] Ignoring conversation without a valid id.",
          conversation
        );
      }

      continue;
    }

    conversationsById.set(
      id,
      conversation
    );
  }

  return Array.from(
    conversationsById.values()
  );
}

export function ChatSidebar({
  conversations,
  activeId,
  onSelect,
  onNewChat,
  onArchive,
  onRestore,
  onDelete,
  includeArchived,
  setIncludeArchived,
  isLoading = false,
}: ChatSidebarProps) {
  const [search, setSearch] =
    useState("");

  const normalizedSearch =
    search.trim().toLowerCase();

  const normalizedConversations =
    useMemo(
      () =>
        normalizeConversations(
          conversations
        ),
      [conversations]
    );

  const filteredConversations =
    useMemo(() => {
      if (!normalizedSearch) {
        return normalizedConversations;
      }

      return normalizedConversations.filter(
        (conversation) => {
          const title =
            conversation.title
              ?.trim()
              .toLowerCase() ?? "";

          return title.includes(
            normalizedSearch
          );
        }
      );
    }, [
      normalizedConversations,
      normalizedSearch,
    ]);

  const handleArchivedToggle =
    () => {
      setIncludeArchived(
        !includeArchived
      );
    };

  return (
    <aside className="flex h-full w-full shrink-0 flex-col bg-background md:w-72">
      <div className="shrink-0 border-b border-border/30 px-3 pb-3 pt-4">
        <Button
          type="button"
          variant="outline"
          onClick={onNewChat}
          className="h-10 w-full justify-start gap-2.5 rounded-xl border-border/50 bg-background text-sm font-medium shadow-none transition-colors hover:bg-muted/60"
        >
          <Plus className="h-4 w-4 shrink-0 text-muted-foreground" />

          <span>
            New chat
          </span>
        </Button>

        <div className="relative mt-3">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground/50" />

          <Input
            type="text"
            value={search}
            onChange={(event) =>
              setSearch(
                event.target.value
              )
            }
            placeholder="Search conversations"
            aria-label="Search conversations"
            autoComplete="off"
            className="h-9 rounded-xl border-transparent bg-muted/30 pl-9 pr-9 text-sm shadow-none transition-colors placeholder:text-muted-foreground/45 hover:bg-muted/45 focus-visible:border-border/50 focus-visible:bg-muted/40 focus-visible:ring-0"
          />

          {search.length > 0 && (
            <button
              type="button"
              onClick={() =>
                setSearch("")
              }
              aria-label="Clear conversation search"
              className="absolute right-2 top-1/2 flex h-6 w-6 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground/50 transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        <button
          type="button"
          onClick={
            handleArchivedToggle
          }
          aria-pressed={
            includeArchived
          }
          className={cn(
            "mt-2 flex h-8 w-full items-center justify-between rounded-lg px-2.5 text-xs font-medium transition-colors",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            includeArchived
              ? "bg-primary/5 text-primary"
              : "text-muted-foreground hover:bg-muted/40 hover:text-foreground"
          )}
        >
          <span>
            {includeArchived
              ? "All conversations"
              : "Active conversations"}
          </span>

          <span
            aria-hidden="true"
            className={cn(
              "h-1.5 w-1.5 rounded-full transition-colors",
              includeArchived
                ? "bg-primary"
                : "bg-muted-foreground/30"
            )}
          />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 py-2">
        <ConversationList
          conversations={
            filteredConversations
          }
          activeId={activeId}
          onSelect={onSelect}
          onArchive={onArchive}
          onRestore={onRestore}
          onDelete={onDelete}
          isLoading={isLoading}
          emptyState={
            normalizedSearch
              ? "search"
              : "default"
          }
        />
      </div>
    </aside>
  );
}