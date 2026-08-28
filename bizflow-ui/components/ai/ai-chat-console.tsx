'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { AIProvider, IMessage } from '@/features/ai/types';
import { DEFAULT_AI_PROVIDER } from '@/features/ai/constants';
import {
  useActiveConversations,
  useMessages,
  useArchiveConversation,
  useRestoreConversation,
  useDeleteConversation,
  useConfirmTool,
  useAIChatStream,
} from '@/features/ai/hooks';
import { useToast } from '@/hooks/use-toast';

import { ChatSidebar } from './chat-sidebar';
import { ChatMessage } from './chat-message';
import { ChatInput } from './chat-input';
import { cn } from '@/lib/utils';

interface AIChatConsoleProps {
  initialConversationId?: string;
}

// ─── Gemini Gradient Text ───────────────────────────────────────────────────
function GeminiGradientText({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        'bg-gradient-to-r from-[#4285F4] via-[#9B72CB] to-[#D96570] bg-clip-text text-transparent',
        className
      )}
    >
      {children}
    </span>
  );
}

export const AIChatConsole: React.FC<AIChatConsoleProps> = ({ initialConversationId }) => {
  const [includeArchived, setIncludeArchived] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState<AIProvider>(DEFAULT_AI_PROVIDER);
  const [sendError, setSendError] = useState<string | null>(null);
  const [draftMessage, setDraftMessage] = useState<string | null>(null);

  const { toast } = useToast();

  // Sidebar & conversation management
  const { data: convsData, isLoading: isLoadingConvs } = useActiveConversations();
  const archiveConv = useArchiveConversation();
  const restoreConv = useRestoreConversation();
  const deleteConv = useDeleteConversation();
  const confirmTool = useConfirmTool();

  // Chat stream
  const {
    conversationId,
    setConversationId,
    messages,
    setMessages,
    isStreaming,
    error: streamError,
    sendMessage,
    stopStreaming,
  } = useAIChatStream(initialConversationId);

  // Sync route params
  useEffect(() => {
    if (initialConversationId) {
      setConversationId(initialConversationId);
    }
  }, [initialConversationId, setConversationId]);

  // Fetch messages for existing conversations
  const { data: fetchedMessagesData } = useMessages(conversationId || '', undefined, {
    enabled: !!conversationId,
  });

  useEffect(() => {
    if (!fetchedMessagesData) return;
    const rawItems = fetchedMessagesData?.data?.items ?? fetchedMessagesData?.data;
    if (Array.isArray(rawItems)) {
      setMessages(rawItems);
    }
  }, [fetchedMessagesData, setMessages]);

  // Auto-scroll to bottom
  const scrollRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (messages.length > 0) {
      requestAnimationFrame(() => {
        scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
      });
    }
  }, [messages, isStreaming]);

  const handleNewChat = () => {
    setConversationId(undefined);
    setMessages([]);
    setSendError(null);
    setDraftMessage(null);
  };

  const handleSelectConversation = (id: string) => {
    setConversationId(id);
    setSendError(null);
    setDraftMessage(null);
  };

  const handleSend = (messageText: string, fileIds?: string[]) => {
    const trimmed = messageText.trim();
    if (!trimmed || isStreaming) return;
    setSendError(null);
    sendMessage(trimmed, {
      provider: selectedProvider,
      fileIds: fileIds && fileIds.length > 0 ? fileIds : undefined,
    });
  };

  // ─── Behaviours ───────────────────────────────────────────────────────────

  const handleRegenerate = useCallback(() => {
    const lastUserMsg = [...messages].reverse().find((m) => m.role === 'user');
    if (!lastUserMsg?.content) {
      toast.error('Nothing to regenerate', 'No previous user message found.');
      return;
    }
    setSendError(null);
    sendMessage(lastUserMsg.content, { provider: selectedProvider });
  }, [messages, selectedProvider, sendMessage, toast]);

  const handleEdit = useCallback((msg: IMessage) => {
    if (msg.role === 'user' && msg.content) {
      setDraftMessage(msg.content);
      requestAnimationFrame(() => {
        scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
      });
    }
  }, []);

  const handleShare = useCallback((msg: IMessage) => {
    if (!msg.content) return;
    navigator.clipboard.writeText(msg.content);
    toast.success('Copied to clipboard', 'Message content copied.');
  }, [toast]);

  const handleConfirmTool = async (toolCallId: string, confirm = true) => {
    try {
      await confirmTool.mutateAsync({ tool_call_id: toolCallId, confirm });
      toast.success(
        'Action Processed',
        confirm ? 'Tool execution approved.' : 'Tool execution cancelled.'
      );
    } catch (err: any) {
      toast.error(
        'Tool Confirmation Failed',
        err?.message || 'Could not process tool confirmation'
      );
    }
  };

  const activeError = sendError || streamError;
  const rawConvs = convsData?.data?.items ?? convsData?.data;
  const conversationsList = Array.isArray(rawConvs) ? rawConvs : [];
  const hasMessages = messages.length > 0;

  return (
    <div className="flex h-full bg-background">
      <ChatSidebar
        conversations={conversationsList}
        activeId={conversationId}
        onSelect={handleSelectConversation}
        onNewChat={handleNewChat}
        onArchive={(id) => archiveConv.mutate(id)}
        onRestore={(id) => restoreConv.mutate(id)}
        onDelete={(id) => deleteConv.mutate({ id })}
        includeArchived={includeArchived}
        setIncludeArchived={setIncludeArchived}
        isLoading={isLoadingConvs}
      />

      <div className="flex-1 flex flex-col h-full overflow-hidden bg-background relative">
        {!hasMessages ? (
          /* ═══════════════════════════════════════════════════════════════
             EMPTY STATE
             ═══════════════════════════════════════════════════════════════ */
          <div className="flex-1 flex flex-col items-center justify-center p-6 space-y-10 animate-fade-in">
            <div className="flex flex-col items-center text-center space-y-4 max-w-lg">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                className="h-12 w-12"
              >
                <path
                  d="M12 2L14.4 9.6L22 12L14.4 14.4L12 22L9.6 14.4L2 12L9.6 9.6L12 2Z"
                  fill="url(#gemini-empty)"
                />
                <defs>
                  <linearGradient
                    id="gemini-empty"
                    x1="2"
                    y1="2"
                    x2="22"
                    y2="22"
                    gradientUnits="userSpaceOnUse"
                  >
                    <stop stopColor="#4285F4" />
                    <stop offset="0.5" stopColor="#9B72CB" />
                    <stop offset="1" stopColor="#D96570" />
                  </linearGradient>
                </defs>
              </svg>

              <h2 className="text-3xl font-semibold tracking-tight">
                Where should we <GeminiGradientText>start?</GeminiGradientText>
              </h2>
              <p className="text-sm text-muted-foreground leading-relaxed max-w-sm">
                Ask business queries, trigger catalog actions, inspect document knowledge bases, or analyze organization usage.
              </p>
            </div>

            <div className="w-full max-w-[680px] px-4">
              <ChatInput
                onSend={handleSend}
                isStreaming={isStreaming}
                onStop={stopStreaming}
                disabled={false}
                // TODO: Wire draftValue into ChatInput so Edit populates the field
                // draftValue={draftMessage}
                // onClearDraft={() => setDraftMessage(null)}
              />
            </div>
          </div>
        ) : (
          /* ═══════════════════════════════════════════════════════════════
             ACTIVE CHAT
             ═══════════════════════════════════════════════════════════════ */
          <div className="flex-1 flex flex-col h-full overflow-hidden relative">
            <div className="flex-1 overflow-y-auto">
              <div className="max-w-3xl mx-auto w-full px-4 md:px-6 py-6 space-y-0">
                {messages.map((msg, idx) => {
                  const previousMsg = idx > 0 ? messages[idx - 1] : undefined;
                  const isConsecutive = !!previousMsg && previousMsg.role === msg.role;

                  return (
                    <ChatMessage
                      key={msg.id || idx}
                      message={msg}
                      isConsecutive={isConsecutive}
                      isStreaming={
                        isStreaming &&
                        idx === messages.length - 1 &&
                        msg.role === 'assistant'
                      }
                      onConfirmTool={handleConfirmTool}
                      isConfirmingTool={confirmTool.isPending}
                      onRegenerate={handleRegenerate}
                      onEdit={() => handleEdit(msg)}
                      onShare={() => handleShare(msg)}
                    />
                  );
                })}

                {activeError && (
                  <div className="p-3 my-4 bg-destructive/10 border border-destructive/30 rounded-lg text-destructive text-xs">
                    {activeError}
                  </div>
                )}
                <div ref={scrollRef} className="h-4" />
              </div>
            </div>

            <ChatInput
              onSend={handleSend}
              isStreaming={isStreaming}
              onStop={stopStreaming}
              disabled={false}
              // TODO: Wire draftValue into ChatInput so Edit populates the field
              // draftValue={draftMessage}
              // onClearDraft={() => setDraftMessage(null)}
            />
          </div>
        )}
      </div>
    </div>
  );
};