"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import type {
  AIProvider,
  AIUIContext,
  IConversation,
  IMessage,
} from "@/features/ai/types";

import { DEFAULT_AI_PROVIDER } from "@/features/ai/constants";

import {
  useAIChatStream,
  useArchiveConversation,
  useConfirmTool,
  useConversation,
  useDeleteConversation,
  useInfiniteConversations,
  useMessages,
  useRestoreConversation,
} from "@/features/ai/hooks";

import { useToast } from "@/hooks/use-toast";
import { copyToClipboard } from "@/lib/copy-to-clipboard";
import { cn } from "@/lib/utils";

import { ChatSidebar } from "./chat-sidebar";
import { ChatInput } from "./chat-input";
import {
  AssistantAvatar,
  CHAT_COLUMN,
  ChatMessage,
} from "./chat-message";

interface AIChatConsoleProps {
  initialConversationId?: string;

  provider?: AIProvider;
  onProviderChange?: (provider: AIProvider) => void;

  mobileSidebarOpen?: boolean;
  onMobileSidebarChange?: (open: boolean) => void;

  onConversationChange?: (conversationId?: string) => void;
  initialContext?: AIUIContext;
}

const SCROLL_BOTTOM_THRESHOLD = 120;

const isVisibleMessage = (message: IMessage) =>
  message.role !== "system";

function formatContextPart(value?: string) {
  if (!value) {
    return undefined;
  }

  return value
    .replace(/_/g, " ")
    .replace(/-/g, " ")
    .replace(/\b\w/g, (char) =>
      char.toUpperCase()
    );
}

export function AIChatConsole({
  initialConversationId,
  provider,
  mobileSidebarOpen: externalMobileOpen,
  onMobileSidebarChange,
  onConversationChange,
  initialContext,
}: AIChatConsoleProps) {
  const { toast } = useToast();

  const [includeArchived, setIncludeArchived] = useState(false);

  const [internalProvider] = useState<AIProvider>(
    DEFAULT_AI_PROVIDER
  );

  const [internalMobileOpen, setInternalMobileOpen] =
    useState(false);

  const selectedProvider =
    provider ?? internalProvider;

  const mobileSidebarOpen =
    externalMobileOpen ?? internalMobileOpen;

  const setMobileSidebarOpen =
    onMobileSidebarChange ?? setInternalMobileOpen;

  // ---------------------------------------------------------------------------
  // Conversation collection
  // ---------------------------------------------------------------------------

  const {
    conversations: conversationHistory,
    isLoading: isLoadingConversations,
    isFetchingNextPage,
    hasNextPage,
    fetchNextPage,
  } = useInfiniteConversations({
    page_size: 20,
    include_archived: includeArchived,
    include_deleted: false,
    sort_by: "last_message_at",
    sort_desc: true,
  });

  const archiveConversation =
    useArchiveConversation();

  const restoreConversation =
    useRestoreConversation();

  const deleteConversation =
    useDeleteConversation();

  const confirmTool =
    useConfirmTool();

  // ---------------------------------------------------------------------------
  // Streaming conversation state
  // ---------------------------------------------------------------------------

  const {
    conversationId,
    setConversationId,
    messages,
    setMessages,
    isStreaming,
    error: streamError,
    sendMessage,
    stopStreaming,
  } = useAIChatStream(
    initialConversationId
  );

  // ---------------------------------------------------------------------------
  // Active conversation authority
  // ---------------------------------------------------------------------------

  /**
   * Do not depend exclusively on the paginated conversation list for the
   * currently active conversation.
   *
   * A newly created conversation can already have:
   *
   *   conversation_id + generated title committed on the backend
   *
   * while the collection query is still holding its previous page result.
   *
   * Fetching the active conversation independently gives the UI an
   * authoritative record for its title and metadata as soon as the ID exists.
   */
  const {
    data: activeConversationData,
    isLoading: isLoadingActiveConversation,
  } = useConversation(
    conversationId ?? "",
    {
      enabled: Boolean(
        conversationId
      ),
    }
  );

  const activeConversationFromServer =
    activeConversationData?.data;

  /**
   * Merge the authoritative active conversation into the loaded history.
   *
   * Existing conversations keep their server-provided ordering. A newly created
   * conversation is prepended until the first history page reconciles.
   */
  const conversations =
    useMemo<IConversation[]>(() => {
      if (
        !activeConversationFromServer
      ) {
        return conversationHistory;
      }

      const existingIndex =
        conversationHistory.findIndex(
          (conversation) =>
            conversation.id ===
            activeConversationFromServer.id
        );

      if (
        existingIndex === -1
      ) {
        return [
          activeConversationFromServer,
          ...conversationHistory,
        ];
      }

      const merged =
        [...conversationHistory];

      merged[existingIndex] = {
        ...conversationHistory[
          existingIndex
        ],
        ...activeConversationFromServer,
      };

      return merged;
    }, [
      activeConversationFromServer,
      conversationHistory,
    ]);

  const activeConversation =
    useMemo(
      () =>
        conversations.find(
          (conversation) =>
            conversation.id ===
            conversationId
        ),
      [
        conversationId,
        conversations,
      ]
    );

  // ---------------------------------------------------------------------------
  // URL / parent synchronization
  // ---------------------------------------------------------------------------

  /**
   * Keep the parent/router synchronized with the console's authoritative
   * conversation ID.
   *
   * The ref prevents router-driven re-renders from publishing the same ID
   * repeatedly.
   */
  const lastPublishedConversationRef =
    useRef<string | undefined>(
      initialConversationId
    );

  useEffect(() => {
    if (
      lastPublishedConversationRef.current ===
      conversationId
    ) {
      return;
    }

    lastPublishedConversationRef.current =
      conversationId;

    onConversationChange?.(
      conversationId
    );
  }, [
    conversationId,
    onConversationChange,
  ]);

  // ---------------------------------------------------------------------------
  // Persisted messages
  // ---------------------------------------------------------------------------

  const {
    data: fetchedMessagesData,
    isLoading: isLoadingMessages,
  } = useMessages(
    conversationId ?? "",
    undefined,
    {
      enabled:
        Boolean(
          conversationId
        ) &&
        !isStreaming,
    }
  );

  /**
   * Local streamed messages remain authoritative while generation is active.
   *
   * This prevents a background messages query from replacing an incomplete
   * streamed assistant response with an older persisted snapshot.
   */
  useEffect(() => {
    if (
      !fetchedMessagesData ||
      isStreaming
    ) {
      return;
    }

    const items =
      fetchedMessagesData.data?.items;

    if (items) {
      setMessages(
        items.filter(
          isVisibleMessage
        )
      );
    }
  }, [
    fetchedMessagesData,
    isStreaming,
    setMessages,
  ]);

  // ---------------------------------------------------------------------------
  // Isolated chat scrolling
  // ---------------------------------------------------------------------------

  const messageContainerRef =
    useRef<HTMLDivElement>(
      null
    );

  const userIsAtBottomRef =
    useRef(true);

  const [
    showJumpToLatest,
    setShowJumpToLatest,
  ] = useState(false);

  /**
   * Scroll ONLY the chat message container.
   *
   * Never use scrollIntoView() here. scrollIntoView() is allowed to move
   * ancestor scroll containers, which can cause the surrounding BizFlow
   * dashboard/page to jump while AI tokens are streaming.
   */
  const scrollChatToBottom =
    useCallback(() => {
      const container =
        messageContainerRef.current;

      if (!container) {
        return;
      }

      container.scrollTo({
        top:
          container.scrollHeight,
        behavior: "auto",
      });
    }, []);

  const resetScrollTracking =
    useCallback(() => {
      userIsAtBottomRef.current =
        true;

      setShowJumpToLatest(
        false
      );
    }, []);

  /**
   * Track whether the user intentionally moved away from the bottom.
   *
   * Once the user scrolls upward, streaming stops following automatically.
   * When they return near the bottom, automatic following resumes.
   */
  const handleMessageScroll =
    useCallback(() => {
      const container =
        messageContainerRef.current;

      if (!container) {
        return;
      }

      const distanceFromBottom =
        container.scrollHeight -
        container.scrollTop -
        container.clientHeight;

      const isAtBottom =
        distanceFromBottom <=
        SCROLL_BOTTOM_THRESHOLD;

      userIsAtBottomRef.current =
        isAtBottom;

      setShowJumpToLatest(
        !isAtBottom
      );
    }, []);

  /**
   * Keep streaming visually attached to the newest token only when the user
   * has not intentionally scrolled away.
   *
   * "auto" scrolling is intentional:
   * smooth scrolling on every streamed token creates a queue of animations
   * and makes the interface feel stuck or resistant to manual scrolling.
   */
  useEffect(() => {
    if (
      messages.length === 0 ||
      !userIsAtBottomRef.current
    ) {
      return;
    }

    const frameId =
      requestAnimationFrame(
        scrollChatToBottom
      );

    return () => {
      cancelAnimationFrame(
        frameId
      );
    };
  }, [
    messages,
    isStreaming,
    scrollChatToBottom,
  ]);

  const handleJumpToLatest =
    useCallback(() => {
      resetScrollTracking();

      scrollChatToBottom();
    }, [
      resetScrollTracking,
      scrollChatToBottom,
    ]);

  // ---------------------------------------------------------------------------
  // Conversation history pagination
  // ---------------------------------------------------------------------------

  const handleLoadOlderConversations =
    useCallback(() => {
      if (
        !hasNextPage ||
        isFetchingNextPage
      ) {
        return;
      }

      void fetchNextPage();
    }, [
      fetchNextPage,
      hasNextPage,
      isFetchingNextPage,
    ]);

  // ---------------------------------------------------------------------------
  // Mobile sidebar
  // ---------------------------------------------------------------------------

  useEffect(() => {
    if (conversationId) {
      setMobileSidebarOpen(
        false
      );
    }
  }, [
    conversationId,
    setMobileSidebarOpen,
  ]);

  // ---------------------------------------------------------------------------
  // Conversation actions
  // ---------------------------------------------------------------------------

  const switchConversation =
    useCallback(
      (
        nextConversationId:
          | string
          | undefined
      ) => {
        if (
          nextConversationId ===
          conversationId
        ) {
          setMobileSidebarOpen(
            false
          );

          return;
        }

        if (isStreaming) {
          stopStreaming();
        }

        /**
         * Remove previous conversation content immediately.
         *
         * Without this, the old conversation can remain visible for a short
         * period while the newly selected conversation query resolves.
         */
        setMessages([]);

        resetScrollTracking();

        setConversationId(
          nextConversationId
        );

        setMobileSidebarOpen(
          false
        );
      },
      [
        conversationId,
        isStreaming,
        resetScrollTracking,
        setConversationId,
        setMessages,
        setMobileSidebarOpen,
        stopStreaming,
      ]
    );

  const handleNewChat =
    useCallback(() => {
      switchConversation(
        undefined
      );
    }, [
      switchConversation,
    ]);

  const handleSelectConversation =
    useCallback(
      (id: string) => {
        switchConversation(id);
      },
      [
        switchConversation,
      ]
    );

  const handleArchive =
    useCallback(
      (id: string) => {
        archiveConversation.mutate(
          id,
          {
            onSuccess: () => {
              if (
                id ===
                conversationId
              ) {
                handleNewChat();
              }
            },
          }
        );
      },
      [
        archiveConversation,
        conversationId,
        handleNewChat,
      ]
    );

  const handleRestore =
    useCallback(
      (id: string) => {
        restoreConversation.mutate(
          id
        );
      },
      [
        restoreConversation,
      ]
    );

  const handleDelete =
    useCallback(
      (id: string) => {
        deleteConversation.mutate(
          { id },
          {
            onSuccess: () => {
              if (
                id ===
                conversationId
              ) {
                handleNewChat();
              }
            },
          }
        );
      },
      [
        conversationId,
        deleteConversation,
        handleNewChat,
      ]
    );

  // ---------------------------------------------------------------------------
  // Chat actions
  // ---------------------------------------------------------------------------

  const handleSend =
    useCallback(
      (
        messageText: string,
        fileIds?: string[]
      ) => {
        const message =
          messageText.trim();

        if (
          !message ||
          isStreaming
        ) {
          return;
        }

        resetScrollTracking();

        void sendMessage(
          message,
          {
            provider:
              selectedProvider,

            fileIds:
              fileIds?.length
                ? fileIds
                : undefined,

            context:
              initialContext,
          }
        );
      },
      [
        isStreaming,
        resetScrollTracking,
        selectedProvider,
        sendMessage,
        initialContext,
      ]
    );

  const handleRegenerate =
    useCallback(() => {
      const lastUserMessage =
        [...messages]
          .reverse()
          .find(
            (message) =>
              message.role ===
              "user"
          );

      if (
        !lastUserMessage?.content
      ) {
        toast.error(
          "Nothing to regenerate",
          "No previous user message was found."
        );

        return;
      }

      resetScrollTracking();

      void sendMessage(
        lastUserMessage.content,
        {
          provider:
            selectedProvider,
          context:
            initialContext,
        }
      );
    }, [
      messages,
      resetScrollTracking,
      selectedProvider,
      sendMessage,
      initialContext,
      toast,
    ]);

  /**
   * ChatInput does not currently expose a controlled draft/edit contract.
   *
   * Keep edit behavior contained instead of introducing hidden local state
   * that the composer cannot consume.
   */
  const handleEdit =
    useCallback(
      (message: IMessage) => {
        if (
          message.role !==
            "user" ||
          !message.content
        ) {
          return;
        }

        toast.error(
          "Editing unavailable",
          "Message editing is not connected to the composer yet."
        );
      },
      [toast]
    );

  const handleShare =
    useCallback(
      async (
        message: IMessage
      ) => {
        if (
          !message.content
        ) {
          return;
        }

        const copied =
          await copyToClipboard(
            message.content
          );

        if (copied) {
          toast.success(
            "Copied",
            "Message copied to your clipboard."
          );

          return;
        }

        toast.error(
          "Copy failed",
          "The message could not be copied."
        );
      },
      [toast]
    );

  const handleConfirmTool =
    useCallback(
      async (
        toolCallId: string,
        confirm = true
      ) => {
        try {
          await confirmTool.mutateAsync(
            {
              tool_call_id:
                toolCallId,
              confirm,
            }
          );

          toast.success(
            confirm
              ? "Action approved"
              : "Action cancelled",
            confirm
              ? "Tool execution was approved."
              : "Tool execution was cancelled."
          );
        } catch (
          error: unknown
        ) {
          const message =
            error instanceof Error
              ? error.message
              : "Could not process tool confirmation.";

          toast.error(
            "Tool confirmation failed",
            message
          );
        }
      },
      [
        confirmTool,
        toast,
      ]
    );

  // ---------------------------------------------------------------------------
  // Derived UI state
  // ---------------------------------------------------------------------------

  const visibleMessages =
    useMemo(
      () =>
        messages.filter(
          isVisibleMessage
        ),
      [messages]
    );

  const hasMessages =
    visibleMessages.length > 0;

  const showMessageLoadingState =
    Boolean(
      conversationId
    ) &&
    isLoadingMessages &&
    !hasMessages &&
    !isStreaming;

  const showConversationHeaderLoading =
    Boolean(
      conversationId
    ) &&
    isLoadingActiveConversation &&
    !activeConversation;

  const conversationTitle =
    activeConversation
      ?.title?.trim() ||
    (showConversationHeaderLoading
      ? "Loading conversation…"
      : "Conversation");

  const contextLabel =
    useMemo(() => {
      const moduleLabel =
        formatContextPart(
          initialContext?.module
        );

      if (!moduleLabel) {
        return undefined;
      }

      const resourceLabel =
        formatContextPart(
          initialContext?.resource
        );

      return resourceLabel
        ? `${moduleLabel} / ${resourceLabel}`
        : moduleLabel;
    }, [initialContext]);

  const sidebarProps = {
    conversations,
    activeId:
      conversationId,
    onSelect:
      handleSelectConversation,
    onNewChat:
      handleNewChat,
    onArchive:
      handleArchive,
    onRestore:
      handleRestore,
    onDelete:
      handleDelete,
    includeArchived,
    setIncludeArchived,
    isLoading:
      isLoadingConversations,
  };

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div className="flex h-full min-h-0 min-w-0 overflow-hidden bg-transparent">
      {/* Desktop sidebar */}
      <aside className="hidden h-full min-h-0 shrink-0 border-r border-border/30 bg-transparent md:flex md:flex-col">
        <div className="min-h-0 flex-1 overflow-hidden">
          <ChatSidebar
            {...sidebarProps}
          />
        </div>

        {hasNextPage && (
          <div className="shrink-0 border-t border-border/20 px-3 py-2">
            <button
              type="button"
              onClick={
                handleLoadOlderConversations
              }
              disabled={
                isFetchingNextPage
              }
              className={cn(
                "flex h-8 w-full items-center justify-center rounded-lg px-3",
                "text-xs font-medium text-muted-foreground transition-colors",
                "hover:bg-muted/60 hover:text-foreground",
                "disabled:cursor-not-allowed disabled:opacity-60"
              )}
            >
              {isFetchingNextPage
                ? "Loading older chats…"
                : "Load older chats"}
            </button>
          </div>
        )}
      </aside>

      {/* Mobile sidebar */}
      <div
        className={cn(
          "fixed inset-0 z-50 md:hidden",
          mobileSidebarOpen
            ? "pointer-events-auto"
            : "pointer-events-none"
        )}
      >
        <button
          type="button"
          aria-label="Close conversations"
          className={cn(
            "absolute inset-0 bg-black/45 backdrop-blur-[2px] transition-opacity duration-200",
            mobileSidebarOpen
              ? "opacity-100"
              : "opacity-0"
          )}
          onClick={() =>
            setMobileSidebarOpen(
              false
            )
          }
        />

        <aside
          className={cn(
            "absolute inset-y-0 left-0 flex h-full w-[min(86vw,320px)] flex-col border-r border-border/40 bg-background shadow-2xl transition-transform duration-200 ease-out",
            mobileSidebarOpen
              ? "translate-x-0"
              : "-translate-x-full"
          )}
        >
          <div className="min-h-0 flex-1 overflow-hidden">
            <ChatSidebar
              {...sidebarProps}
            />
          </div>

          {hasNextPage && (
            <div className="shrink-0 border-t border-border/20 px-3 py-2">
              <button
                type="button"
                onClick={
                  handleLoadOlderConversations
                }
                disabled={
                  isFetchingNextPage
                }
                className={cn(
                  "flex h-8 w-full items-center justify-center rounded-lg px-3",
                  "text-xs font-medium text-muted-foreground transition-colors",
                  "hover:bg-muted/60 hover:text-foreground",
                  "disabled:cursor-not-allowed disabled:opacity-60"
                )}
              >
                {isFetchingNextPage
                  ? "Loading older chats…"
                  : "Load older chats"}
              </button>
            </div>
          )}
        </aside>
      </div>

      {/* Main chat workspace */}
      <main className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-transparent">
        {conversationId && (
          <header className="flex h-11 shrink-0 items-center gap-2 px-4 md:px-6">
            <div className="min-w-0 flex-1">
              <p
                title={
                  conversationTitle
                }
                className="truncate text-sm font-medium text-foreground"
              >
                {
                  conversationTitle
                }
              </p>
            </div>

            {contextLabel && (
              <span className="hidden h-6 shrink-0 items-center rounded-full border border-border/60 bg-muted/35 px-2.5 text-[11px] font-medium text-muted-foreground sm:inline-flex">
                {contextLabel}
              </span>
            )}
          </header>
        )}

        {showMessageLoadingState ? (
          <div className="flex min-h-0 flex-1 items-center justify-center">
            <div className="flex flex-col items-center gap-3 text-center">
              <div className="h-6 w-6 animate-spin rounded-full border-2 border-muted border-t-foreground/70" />

              <p className="text-sm text-muted-foreground">
                Loading conversation…
              </p>
            </div>
          </div>
        ) : hasMessages ? (
          <>
            <div
              ref={
                messageContainerRef
              }
              onScroll={
                handleMessageScroll
              }
              className={cn(
                "relative min-h-0 flex-1 overflow-y-auto overflow-x-hidden",
                "overscroll-contain touch-pan-y"
              )}
            >
              <div className="w-full py-5 md:py-7">
                {visibleMessages.map(
                  (
                    message,
                    index
                  ) => {
                    const previousMessage =
                      index > 0
                        ? visibleMessages[
                            index -
                              1
                          ]
                        : undefined;

                    const isConsecutive =
                      previousMessage?.role ===
                      message.role;

                    return (
                      <ChatMessage
                        key={
                          message.id
                        }
                        message={
                          message
                        }
                        isConsecutive={
                          isConsecutive
                        }
                        isStreaming={
                          isStreaming &&
                          index ===
                            visibleMessages.length -
                              1 &&
                          message.role ===
                            "assistant"
                        }
                        onConfirmTool={
                          handleConfirmTool
                        }
                        isConfirmingTool={
                          confirmTool.isPending
                        }
                        onRegenerate={
                          handleRegenerate
                        }
                        onEdit={() =>
                          handleEdit(
                            message
                          )
                        }
                        onShare={() =>
                          handleShare(
                            message
                          )
                        }
                      />
                    );
                  }
                )}

                {streamError && (
                  <div
                    className={cn(
                      CHAT_COLUMN,
                      "mt-4"
                    )}
                  >
                    <div className="rounded-xl border border-destructive/25 bg-destructive/5 px-4 py-3 text-sm text-destructive">
                      {
                        streamError
                      }
                    </div>
                  </div>
                )}
              </div>

              {showJumpToLatest && (
                <div className="pointer-events-none sticky bottom-4 flex justify-center px-4">
                  <button
                    type="button"
                    onClick={
                      handleJumpToLatest
                    }
                    className="pointer-events-auto rounded-full border border-border/70 bg-background/95 px-4 py-2 text-xs font-medium text-foreground shadow-lg backdrop-blur-md transition-colors hover:bg-muted"
                  >
                    Jump to latest
                  </button>
                </div>
              )}
            </div>

            <div className="shrink-0 bg-transparent">
              <div
                className={cn(
                  CHAT_COLUMN,
                  "py-3 md:py-4"
                )}
              >
                <ChatInput
                  onSend={
                    handleSend
                  }
                  isStreaming={
                    isStreaming
                  }
                  onStop={
                    stopStreaming
                  }
                  disabled={
                    false
                  }
                />
              </div>
            </div>
          </>
        ) : (
          <div className="flex min-h-0 flex-1 flex-col items-center justify-center overflow-y-auto overscroll-contain px-4 py-10">
            <div
              className={cn(
                CHAT_COLUMN,
                "flex flex-col items-center gap-8 md:gap-10"
              )}
            >
              <div className="flex max-w-lg flex-col items-center gap-4 text-center">
                <AssistantAvatar className="h-12 w-12 text-base md:h-14 md:w-14" />

                <div className="space-y-2">
                  <h1 className="text-2xl font-semibold tracking-tight text-foreground md:text-3xl">
                    Where should we start?
                  </h1>

                  <p className="mx-auto max-w-md text-sm leading-6 text-muted-foreground">
                    Ask about your business, analyze
                    organization data, inspect documents,
                    or perform supported BizFlow actions.
                  </p>

                  {contextLabel && (
                    <div className="pt-1">
                      <span className="inline-flex h-6 items-center rounded-full border border-border/60 bg-muted/35 px-2.5 text-[11px] font-medium text-muted-foreground">
                        {contextLabel}
                      </span>
                    </div>
                  )}
                </div>
              </div>

              <div className="w-full">
                <ChatInput
                  onSend={
                    handleSend
                  }
                  isStreaming={
                    isStreaming
                  }
                  onStop={
                    stopStreaming
                  }
                  disabled={
                    false
                  }
                />
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
