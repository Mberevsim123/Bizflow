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

// ─── Gemini Gradient Diamond ────────────────────────────────────────────────
function GeminiSparkle({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn('shrink-0', className)}
    >
      <path
        d="M12 2L14.4 9.6L22 12L14.4 14.4L12 22L9.6 14.4L2 12L9.6 9.6L12 2Z"
        fill="url(#gemini-gradient)"
      />
      <defs>
        <linearGradient
          id="gemini-gradient"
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
    <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-border/50 bg-muted/40 hover:bg-muted/60 transition-colors select-none">
      {getFileIcon()}
      <span className="text-xs font-medium text-foreground truncate max-w-[200px]">
        {fileName}
      </span>
      {ext && (
        <span className="text-[10px] uppercase font-semibold text-muted-foreground/60 tracking-wider">
          {ext}
        </span>
      )}
    </div>
  );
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

  const rawMsg = message as any;
  const attachments = (rawMsg.attachments || rawMsg.metadata?.attachments) as
    | Array<{ name: string; type?: string }>
    | undefined;
  const ragSources = (rawMsg.rag_sources || rawMsg.metadata?.rag_sources) as
    | Array<{ chunk_id?: string; filename?: string; score?: number }>
    | undefined;

  const handleCopyMessage = async () => {
    if (!message.content) return;
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // ─── System Pill ──────────────────────────────────────────────────────────
  if (isSystem) {
    return (
      <div className="flex justify-center my-8">
        <span className="text-[11px] text-muted-foreground/60 px-3 py-1 rounded-full bg-muted/40 font-medium tracking-wide">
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
        'group relative w-full flex',
        isConsecutive ? 'mt-2' : 'mt-6',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      {isUser ? (
        /* ═══════════════════════════════════════════════════════════════
           USER MESSAGE — right-aligned inside centered column
           ═══════════════════════════════════════════════════════════════ */
        <div className="flex flex-col items-end text-right max-w-[85%]">
          {/* Attachments */}
          {attachments && attachments.length > 0 && (
            <div className="flex flex-wrap justify-end gap-2 mb-2">
              {attachments.map((file, idx) => (
                <DocumentBadge key={idx} file={file} />
              ))}
            </div>
          )}

          {/* Bubble */}
          <div
            className={cn(
              'relative text-left',
              'bg-accent/60 dark:bg-accent/40 text-foreground',
              'rounded-2xl rounded-tr-md',
              'px-4 py-3',
              'shadow-xs border border-border/40'
            )}
          >
            {message.content ? (
              <div className="whitespace-pre-wrap leading-relaxed text-[15px] font-normal text-foreground">
                {message.content}
              </div>
            ) : (
              <div className="flex items-center gap-1.5 py-1">
                <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce [animation-delay:-0.3s]" />
                <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce [animation-delay:-0.15s]" />
                <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce" />
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex items-center gap-1 mt-1.5 px-1">
            {onEdit && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onEdit}
                className="h-6 px-2 text-[11px] text-muted-foreground/50 hover:text-foreground hover:bg-transparent gap-1"
              >
                <Pencil className="h-3 w-3" />
                Edit
              </Button>
            )}

            <Button
              variant="ghost"
              size="sm"
              onClick={handleCopyMessage}
              className="h-6 px-2 text-[11px] text-muted-foreground/50 hover:text-foreground hover:bg-transparent gap-1"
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
                className="h-6 px-2 text-[11px] text-muted-foreground/50 hover:text-foreground hover:bg-transparent gap-1"
              >
                <Share2 className="h-3 w-3" />
                Share
              </Button>
            )}

            {formattedTime && (
              <span className="text-[11px] text-muted-foreground/30 ml-1">
                {formattedTime}
              </span>
            )}
          </div>
        </div>
      ) : (
        /* ═══════════════════════════════════════════════════════════════
           AI MESSAGE — left-aligned inside centered column
           ═══════════════════════════════════════════════════════════════ */
        <div className="flex items-start gap-3 max-w-[85%]">
          {/* Avatar */}
          {!isConsecutive ? (
            <div className="shrink-0 w-8 flex justify-center pt-1">
              <GeminiSparkle className="h-5 w-5" />
            </div>
          ) : (
            <div className="shrink-0 w-8" />
          )}

          <div className="flex flex-col items-start text-left min-w-0">
            {/* Attachments */}
            {attachments && attachments.length > 0 && (
              <div className="flex flex-wrap gap-2 mb-2">
                {attachments.map((file, idx) => (
                  <DocumentBadge key={idx} file={file} />
                ))}
              </div>
            )}

            {/* Content */}
            <div className="w-full">
              {message.content ? (
                <AIMessageContent
                  content={message.content}
                  isStreaming={isStreaming}
                />
              ) : (
                <div className="flex items-center gap-1.5 py-2">
                  <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce [animation-delay:-0.3s]" />
                  <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce [animation-delay:-0.15s]" />
                  <span className="h-2 w-2 rounded-full bg-primary/40 animate-bounce" />
                </div>
              )}

              {/* RAG Sources */}
              {ragSources && ragSources.length > 0 && (
                <div className="mt-3 flex items-center gap-1.5 flex-wrap">
                  <BookOpen className="h-3 w-3 text-muted-foreground/50 shrink-0" />
                  <span className="text-[10px] text-muted-foreground/50 font-medium mr-1 shrink-0">
                    Sources
                  </span>
                  {ragSources.map((src, idx) => (
                    <Badge
                      key={src.chunk_id || idx}
                      variant="outline"
                      className="text-[10px] px-2 py-0 h-5 bg-transparent border-border/40 text-muted-foreground/70 font-mono max-w-[180px] truncate hover:bg-muted/40 cursor-default"
                      title={src.filename || `Chunk #${idx + 1}`}
                    >
                      {src.filename || `Chunk #${idx + 1}`}
                    </Badge>
                  ))}
                </div>
              )}

              {/* Tool Cards */}
              {message.tool_calls && message.tool_calls.length > 0 && (
                <div className="mt-3 space-y-2 text-left w-full">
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
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              {formattedTime && (
                <span className="text-[11px] text-muted-foreground/40 font-medium">
                  {formattedTime}
                </span>
              )}

              {message.token_usage?.total_tokens ? (
                <span className="text-[11px] text-muted-foreground/30">
                  · {message.token_usage.total_tokens} tokens
                </span>
              ) : null}

              {message.is_summary && (
                <Badge
                  variant="outline"
                  className="text-[9px] px-1.5 py-0 h-4 border-primary/20 text-primary/70 font-sans bg-transparent"
                >
                  Summary
                </Badge>
              )}

              {message.provider && (
                <span className="text-[9px] uppercase tracking-wider font-semibold text-muted-foreground/30 bg-transparent px-1 py-0.5 rounded font-mono">
                  {message.provider}
                </span>
              )}

              {/* Hover Actions */}
              {message.content && (
                <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={handleCopyMessage}
                    className="h-7 w-7 rounded-full hover:bg-muted text-muted-foreground/50 hover:text-foreground"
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
                      className="h-7 w-7 rounded-full hover:bg-muted text-muted-foreground/50 hover:text-foreground"
                      title="Regenerate"
                      aria-label="Regenerate response"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                    </Button>
                  )}

                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => setLiked(!liked)}
                    className={cn(
                      'h-7 w-7 rounded-full hover:bg-muted',
                      liked
                        ? 'text-blue-500'
                        : 'text-muted-foreground/50 hover:text-foreground'
                    )}
                    title="Good response"
                    aria-label="Good response"
                  >
                    <ThumbsUp
                      className={cn('h-3.5 w-3.5', liked && 'fill-current')}
                    />
                  </Button>

                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => setDisliked(!disliked)}
                    className={cn(
                      'h-7 w-7 rounded-full hover:bg-muted',
                      disliked
                        ? 'text-red-500'
                        : 'text-muted-foreground/50 hover:text-foreground'
                    )}
                    title="Bad response"
                    aria-label="Bad response"
                  >
                    <ThumbsDown
                      className={cn(
                        'h-3.5 w-3.5',
                        disliked && 'fill-current'
                      )}
                    />
                  </Button>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};