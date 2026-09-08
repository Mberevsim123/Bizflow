"use client";

import {
  Archive,
  MessageSquare,
  RotateCcw,
  Search,
  Trash2,
} from "lucide-react";

import type { IConversation } from "@/features/ai/types";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type ConversationListEmptyState =
  | "default"
  | "search";

interface ConversationListProps {
  conversations: IConversation[];
  activeId?: string;
  onSelect: (id: string) => void;
  onArchive: (id: string) => void;
  onRestore?: (id: string) => void;
  onDelete: (id: string) => void;
  isLoading?: boolean;
  emptyState?: ConversationListEmptyState;
}

export function ConversationList({
  conversations,
  activeId,
  onSelect,
  onArchive,
  onRestore,
  onDelete,
  isLoading = false,
  emptyState = "default",
}: ConversationListProps) {
  if (isLoading) {
    return (
      <ConversationListLoading />
    );
  }

  if (
    conversations.length === 0
  ) {
    return (
      <ConversationListEmpty
        state={emptyState}
      />
    );
  }

  return (
    <div
      className="space-y-0.5"
      role="list"
      aria-label="Conversations"
    >
      {conversations.map(
        (conversation) => {
          /**
           * ChatSidebar already guarantees that IDs reaching this component
           * are valid and unique. Do not fall back to an array index because
           * that would make row identity unstable when conversations reorder.
           */
          const conversationId =
            conversation.id;

          return (
            <ConversationItem
              key={
                conversationId
              }
              conversation={
                conversation
              }
              isActive={
                conversationId ===
                activeId
              }
              onSelect={
                onSelect
              }
              onArchive={
                onArchive
              }
              onRestore={
                onRestore
              }
              onDelete={
                onDelete
              }
            />
          );
        }
      )}
    </div>
  );
}

interface ConversationItemProps {
  conversation: IConversation;
  isActive: boolean;
  onSelect: (id: string) => void;
  onArchive: (id: string) => void;
  onRestore?: (id: string) => void;
  onDelete: (id: string) => void;
}

function ConversationItem({
  conversation,
  isActive,
  onSelect,
  onArchive,
  onRestore,
  onDelete,
}: ConversationItemProps) {
  const conversationId =
    conversation.id;

  const isArchived =
    conversation.status ===
    "archived";

  const title =
    conversation.title?.trim() ||
    "Untitled Conversation";

  return (
    <div
      role="listitem"
      className={cn(
        "group relative flex min-h-12 items-center rounded-xl transition-colors",
        isActive
          ? "bg-muted text-foreground"
          : "text-muted-foreground hover:bg-muted/50 hover:text-foreground"
      )}
    >
      {isActive && (
        <span
          aria-hidden="true"
          className="absolute bottom-2 left-0 top-2 w-[2px] rounded-full bg-primary"
        />
      )}

      {/* Conversation selection */}
      <button
        type="button"
        onClick={() =>
          onSelect(
            conversationId
          )
        }
        aria-current={
          isActive
            ? "page"
            : undefined
        }
        title={title}
        className={cn(
          "flex min-w-0 flex-1 items-center gap-2.5 rounded-xl px-2.5 py-2 text-left",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
        )}
      >
        <MessageSquare
          className={cn(
            "h-4 w-4 shrink-0",
            isActive
              ? "text-foreground/70"
              : "text-muted-foreground/50"
          )}
        />

        <div className="min-w-0 flex-1">
          <div
            className={cn(
              "truncate text-[13px] leading-5",
              isActive
                ? "font-medium text-foreground"
                : "font-normal"
            )}
          >
            {title}
          </div>

          <div className="mt-0.5 flex min-h-4 items-center gap-1.5">
            {conversation.provider && (
              <span className="truncate text-[10px] font-medium uppercase tracking-wide text-muted-foreground/45">
                {
                  conversation.provider
                }
              </span>
            )}

            {isArchived && (
              <Badge
                variant="outline"
                className="h-4 rounded px-1.5 text-[9px] font-normal text-muted-foreground"
              >
                Archived
              </Badge>
            )}
          </div>
        </div>
      </button>

      {/* Row actions */}
      <div
        className={cn(
          "mr-1 flex shrink-0 items-center gap-0.5 transition-opacity",
          "opacity-100 md:opacity-0 md:group-hover:opacity-100 md:group-focus-within:opacity-100",
          isActive &&
            "md:opacity-100"
        )}
      >
        {isArchived ? (
          onRestore ? (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Restore ${title}`}
              title="Restore conversation"
              className="h-7 w-7 rounded-lg text-muted-foreground hover:bg-background hover:text-foreground"
              onClick={() =>
                onRestore(
                  conversationId
                )
              }
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          ) : null
        ) : (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label={`Archive ${title}`}
            title="Archive conversation"
            className="h-7 w-7 rounded-lg text-muted-foreground hover:bg-background hover:text-foreground"
            onClick={() =>
              onArchive(
                conversationId
              )
            }
          >
            <Archive className="h-3.5 w-3.5" />
          </Button>
        )}

        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={`Delete ${title}`}
          title="Delete conversation"
          className="h-7 w-7 rounded-lg text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
          onClick={() =>
            onDelete(
              conversationId
            )
          }
        >
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}

function ConversationListLoading() {
  return (
    <div
      className="flex flex-col gap-2 px-1 py-2"
      aria-label="Loading conversations"
      aria-busy="true"
    >
      {Array.from(
        {
          length: 5,
        },
        (_, index) => (
          <div
            /**
             * These rows are static placeholders rather than domain records.
             * Their fixed ordinal position is therefore a valid stable key.
             */
            key={`conversation-skeleton-${index}`}
            className="flex h-12 animate-pulse items-center gap-3 rounded-xl px-2"
          >
            <div className="h-4 w-4 rounded bg-muted" />

            <div className="flex-1 space-y-1.5">
              <div className="h-3 w-3/4 rounded bg-muted" />

              <div className="h-2.5 w-1/3 rounded bg-muted/70" />
            </div>
          </div>
        )
      )}
    </div>
  );
}

interface ConversationListEmptyProps {
  state: ConversationListEmptyState;
}

function ConversationListEmpty({
  state,
}: ConversationListEmptyProps) {
  const isSearch =
    state === "search";

  const Icon =
    isSearch
      ? Search
      : MessageSquare;

  return (
    <div className="flex flex-col items-center justify-center px-4 py-12 text-center">
      <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-xl bg-muted/60">
        <Icon className="h-4 w-4 text-muted-foreground" />
      </div>

      <p className="text-xs font-medium text-foreground">
        {isSearch
          ? "No matching conversations"
          : "No conversations yet"}
      </p>

      <p className="mt-1 max-w-44 text-[11px] leading-4 text-muted-foreground">
        {isSearch
          ? "Try a different search term."
          : "Start a new chat and it will appear here automatically."}
      </p>
    </div>
  );
}