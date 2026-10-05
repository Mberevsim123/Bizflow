'use client';

import React, { useState } from 'react';
import { IMessage } from '@/features/ai/types';
import { AIMessageContent } from './ai-message-content';
import { ToolCallCard } from './tool-call-card';
import { formatDateTime } from '@/lib/utils';
import {
  Copy,
  Check,
  RotateCcw,
  FileText,
  FileCode,
  FileSpreadsheet,
  File,
  BookOpen,
  ThumbsUp,
  ThumbsDown,
  Pencil,
  Share2,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { copyToClipboard } from '@/lib/copy-to-clipboard';

interface ChatMessageProps {
  message: IMessage;
  isStreaming?: boolean;
  isConsecutive?: boolean;
  onConfirmTool?: (toolCallId: string, confirm: boolean) => void;
  isConfirmingTool?: boolean;
  onRegenerate?: () => void;
  onEdit?: () => void;
  onShare?: () => void;
}

type MessageAttachment = {
  name: string;
  type?: string;
};

type RagSource = {
  chunk_id?: string;
  filename?: string;
  score?: number;
};

type MessageWithExtendedData = IMessage & {
  attachments?: MessageAttachment[];
  rag_sources?: RagSource[];
};

// ─── Layout constants ───────────────────────────────────────────────────────
// Every message row — user or assistant — is wrapped in this exact
// container. Same max-width, same horizontal padding, on both sides.
// That's what keeps the two message types on a single shared column
// instead of two independently-aligned elements that only coincidentally
// look similar: the user bubble's right edge and the assistant text's
// left edge are always the same distance from the viewport, turn after
// turn, because they're measured from the same box.
export const CHAT_COLUMN = 'mx-auto w-full max-w-3xl px-4 sm:px-6';
export const BUBBLE_MAX_WIDTH = 'max-w-[75%]';

// ─── Assistant avatar ────────────────────────────────────────────────────
// A quiet, brand-neutral mark — a monogram in a bordered circle — rather
// than a decorative gradient icon. It reads as an identity, not an
// illustration, which is the more enterprise-appropriate register.
// Exported so the console's empty state can reuse the identical mark at
// a larger size instead of maintaining a second, divergent brand asset.
export function AssistantAvatar({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        'flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-border bg-card text-[10px] font-semibold tracking-tight text-foreground',
        className
      )}
      aria-hidden="true"
    >
      AI
    </span>
  );
}

// ─── File Chip ─────────────────────────────────────────────────────────────
function DocumentBadge({ file }: { file: { name: string; type?: string } }) {
  const fileName = file.name || 'Document';
  const ext = fileName.split('.').pop()?.toLowerCase() || '';

  const getFileIcon = () => {
    if (['pdf', 'docx', 'doc', 'txt', 'rtf'].includes(ext)) {
      return <FileText className="h-3.5 w-3.5 text-blue-500" />;
    }
    if (['csv', 'xlsx', 'xls', 'json'].includes(ext)) {
      return <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-500" />;
    }
    if (['js', 'ts', 'tsx', 'py', 'java', 'cpp', 'html', 'css'].includes(ext)) {
      return <FileCode className="h-3.5 w-3.5 text-purple-500" />;
    }
    return <File className="h-3.5 w-3.5 text-muted-foreground" />;
  };

  return (
    <div className="inline-flex select-none items-center gap-2 rounded-full border border-border bg-muted/40 px-3 py-1.5 transition-colors hover:bg-muted/60">
      {getFileIcon()}
      <span className="max-w-[200px] truncate text-xs font-medium text-foreground">
        {fileName}
      </span>
      {ext && (
        <span className="text-[10px] font-semibold tracking-wide text-muted-foreground/60">
          {ext}
        </span>
      )}
    </div>
  );
}

// Small typing/loading indicator shared by both message types.
function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 py-1.5">
      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.3s]" />
      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.15s]" />
      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground/40" />
    </div>
  );
}

function formatAgentLabel(value?: string) {
  if (!value) {
    return 'Assistant';
  }

  return value
    .replace(/_agent$/i, '')
    .replace(/^bizflow_/, 'BizFlow ')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export const ChatMessage: React.FC<ChatMessageProps> = ({
  message,
  isStreaming = false,
  isConsecutive = false,
  onConfirmTool,
  isConfirmingTool,
  onRegenerate,
  onEdit,
  onShare,
}) => {
  const [copied, setCopied] = useState(false);
  const [liked, setLiked] = useState(false);
  const [disliked, setDisliked] = useState(false);

  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  const rawMsg = message as MessageWithExtendedData;
  const attachments = (rawMsg.attachments || rawMsg.metadata?.attachments) as
    | MessageAttachment[]
    | undefined;
  const ragSources = (rawMsg.rag_sources || rawMsg.metadata?.rag_sources) as
    | RagSource[]
    | undefined;
  const agent = rawMsg.metadata?.agent as
    | { agent_id?: string; domain?: string; confidence?: string }
    | undefined;
  const collaboratingAgents = rawMsg.metadata?.collaborating_agents as
    | Array<{ agent_id?: string; domain?: string }>
    | undefined;

  const handleCopyMessage = async () => {
    if (!message.content) return;
    const succeeded = await copyToClipboard(message.content);
    if (!succeeded) return;
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // ─── System Pill ──────────────────────────────────────────────────────────
  if (isSystem) {
    return (
      <div className={cn('my-6 flex justify-center', CHAT_COLUMN)}>
        <span className="rounded-full bg-muted/50 px-3 py-1 text-[11px] font-medium tracking-wide text-muted-foreground">
          {message.content}
        </span>
      </div>
    );
  }

  const formattedTime = (() => {
    try {
      return message.created_at ? formatDateTime(message.created_at) : '';
    } catch {
      return '';
    }
  })();

  return (
    <div
      className={cn(
        'group relative w-full',
        CHAT_COLUMN,
        isConsecutive ? 'mt-1.5' : 'mt-6'
      )}
    >
      {isUser ? (
        /* ═══════════════════════════════════════════════════════════════
           USER MESSAGE
           Right-aligned within the shared column. The bubble's right
           edge sits flush with the column's right padding — the exact
           same inset the assistant text below uses on the left — so the
           two turns read as one continuous, evenly margined thread.
           ═══════════════════════════════════════════════════════════════ */
        <div className="flex flex-col items-end">
          {attachments && attachments.length > 0 && (
            <div className={cn('mb-2 flex flex-wrap justify-end gap-2', BUBBLE_MAX_WIDTH)}>
              {attachments.map((file, idx) => (
                <DocumentBadge key={idx} file={file} />
              ))}
            </div>
          )}

          <div
            className={cn(
              BUBBLE_MAX_WIDTH,
              'rounded-2xl rounded-tr-md border border-border bg-muted/60 px-4 py-2.5 text-left'
            )}
          >
            {message.content ? (
              <p className="whitespace-pre-wrap text-[15px] font-normal leading-7 text-foreground">
                {message.content}
              </p>
            ) : (
              <TypingIndicator />
            )}
          </div>

          <div className="mt-1.5 flex items-center gap-0.5 px-0.5">
            {formattedTime && (
              <span className="mr-1 text-[11px] text-muted-foreground/40">
                {formattedTime}
              </span>
            )}

            {onEdit && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onEdit}
                className="h-6 gap-1 px-2 text-[11px] font-normal text-muted-foreground/60 opacity-0 transition-opacity hover:bg-transparent hover:text-foreground group-hover:opacity-100"
              >
                <Pencil className="h-3 w-3" />
                Edit
              </Button>
            )}

            <Button
              variant="ghost"
              size="sm"
              onClick={handleCopyMessage}
              className="h-6 gap-1 px-2 text-[11px] font-normal text-muted-foreground/60 opacity-0 transition-opacity hover:bg-transparent hover:text-foreground group-hover:opacity-100"
            >
              {copied ? (
                <Check className="h-3 w-3 text-emerald-500" />
              ) : (
                <Copy className="h-3 w-3" />
              )}
              {copied ? 'Copied' : 'Copy'}
            </Button>

            {onShare && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onShare}
                className="h-6 gap-1 px-2 text-[11px] font-normal text-muted-foreground/60 opacity-0 transition-opacity hover:bg-transparent hover:text-foreground group-hover:opacity-100"
              >
                <Share2 className="h-3 w-3" />
                Share
              </Button>
            )}
          </div>
        </div>
      ) : (
        /* ═══════════════════════════════════════════════════════════════
           ASSISTANT MESSAGE
           Same column, left edge flush with the column's left padding —
           mirroring the user bubble's right inset exactly. No card, no
           border: the assistant's turn is the neutral "page" the user's
           bubbles float above, which is the legible, low-noise pattern
           enterprise chat products converge on.
           ═══════════════════════════════════════════════════════════════ */
        <div className="min-w-0">
          {!isConsecutive && (
            <div className="mb-2 flex items-center gap-2">
              <AssistantAvatar />
              <span className="text-[13px] font-medium text-foreground/80">
                BizFlow AI
              </span>
              {agent?.agent_id && (
                <Badge
                  variant="outline"
                  className="h-5 border-primary/20 bg-primary/5 px-2 py-0 text-[10px] font-medium text-primary"
                >
                  {formatAgentLabel(agent.agent_id)}
                </Badge>
              )}
              {collaboratingAgents && collaboratingAgents.length > 0 && (
                <Badge
                  variant="outline"
                  className="h-5 border-border/60 bg-transparent px-2 py-0 text-[10px] font-normal text-muted-foreground"
                  title={collaboratingAgents
                    .map((item) => formatAgentLabel(item.agent_id || item.domain))
                    .join(', ')}
                >
                  {collaboratingAgents.length} agents
                </Badge>
              )}
            </div>
          )}

          {attachments && attachments.length > 0 && (
            <div className="mb-2.5 flex flex-wrap gap-2">
              {attachments.map((file, idx) => (
                <DocumentBadge key={idx} file={file} />
              ))}
            </div>
          )}

          <div className="w-full">
            {message.content ? (
              <AIMessageContent content={message.content} isStreaming={isStreaming} />
            ) : (
              <TypingIndicator />
            )}

            {/* RAG Sources */}
            {ragSources && ragSources.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-border/60 pt-3">
                <BookOpen className="h-3 w-3 shrink-0 text-muted-foreground/50" />
                <span className="mr-1 shrink-0 text-[11px] font-medium text-muted-foreground/60">
                  Sources
                </span>
                {ragSources.map((src, idx) => (
                  <Badge
                    key={src.chunk_id || idx}
                    variant="outline"
                    className="h-5 max-w-[180px] truncate border-border/60 bg-transparent px-2 py-0 font-mono text-[10px] font-normal text-muted-foreground/70"
                    title={src.filename || `Chunk #${idx + 1}`}
                  >
                    {src.filename || `Chunk #${idx + 1}`}
                  </Badge>
                ))}
              </div>
            )}

            {/* Tool Cards */}
            {message.tool_calls && message.tool_calls.length > 0 && (
              <div className="mt-3 w-full space-y-2 text-left">
                {message.tool_calls.map((tool, idx) => (
                  <ToolCallCard
                    key={tool.id || idx}
                    toolCall={tool}
                    onConfirm={onConfirmTool}
                    isConfirming={isConfirmingTool}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Footer & Actions */}
          <div className="mt-2.5 flex flex-wrap items-center gap-2">
            {formattedTime && (
              <span className="text-[11px] font-normal text-muted-foreground/50">
                {formattedTime}
              </span>
            )}

            {message.token_usage?.total_tokens ? (
              <span className="text-[11px] font-normal text-muted-foreground/35">
                · {message.token_usage.total_tokens} tokens
              </span>
            ) : null}

            {message.is_summary && (
              <Badge
                variant="outline"
                className="h-4 border-primary/25 bg-transparent px-1.5 py-0 text-[9px] font-normal text-primary/70"
              >
                Summary
              </Badge>
            )}

            {message.provider && (
              <span className="rounded bg-transparent px-1 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-muted-foreground/35">
                {message.provider}
              </span>
            )}

            {/* Hover Actions */}
            {message.content && (
              <div className="flex items-center gap-0.5 opacity-0 transition-opacity duration-150 group-hover:opacity-100">
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={handleCopyMessage}
                  className="h-7 w-7 rounded-full text-muted-foreground/50 hover:bg-muted hover:text-foreground"
                  title="Copy"
                  aria-label="Copy message"
                >
                  {copied ? (
                    <Check className="h-3.5 w-3.5 text-emerald-500" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>

                {onRegenerate && (
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={onRegenerate}
                    className="h-7 w-7 rounded-full text-muted-foreground/50 hover:bg-muted hover:text-foreground"
                    title="Regenerate"
                    aria-label="Regenerate response"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                  </Button>
                )}

                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setLiked((v) => !v)}
                  className={cn(
                    'h-7 w-7 rounded-full hover:bg-muted',
                    liked ? 'text-blue-500' : 'text-muted-foreground/50 hover:text-foreground'
                  )}
                  title="Good response"
                  aria-label="Good response"
                >
                  <ThumbsUp className={cn('h-3.5 w-3.5', liked && 'fill-current')} />
                </Button>

                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setDisliked((v) => !v)}
                  className={cn(
                    'h-7 w-7 rounded-full hover:bg-muted',
                    disliked ? 'text-red-500' : 'text-muted-foreground/50 hover:text-foreground'
                  )}
                  title="Bad response"
                  aria-label="Bad response"
                >
                  <ThumbsDown className={cn('h-3.5 w-3.5', disliked && 'fill-current')} />
                </Button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
