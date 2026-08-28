'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Square, Paperclip, X, FileText, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { useUploadFile } from '@/features/ai/hooks';
import { useToast } from '@/hooks/use-toast';
import { IAIFileResponse } from '@/features/ai/types';

interface ChatInputProps {
  onSend: (message: string, fileIds?: string[]) => void;
  isStreaming: boolean;
  onStop?: () => void;
  disabled?: boolean;
}

// ─── Gemini Gradient Diamond Send Icon ──────────────────────────────────────
function GeminiSendIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M12 2L14.4 9.6L22 12L14.4 14.4L12 22L9.6 14.4L2 12L9.6 9.6L12 2Z"
        fill="url(#gemini-send-gradient)"
      />
      <defs>
        <linearGradient
          id="gemini-send-gradient"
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

export const ChatInput: React.FC<ChatInputProps> = ({
  onSend,
  isStreaming,
  onStop,
  disabled = false,
}) => {
  const [text, setText] = useState('');
  const [isFocused, setIsFocused] = useState(false);
  const [attachedFiles, setAttachedFiles] = useState<IAIFileResponse[]>([]);

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const uploadFile = useUploadFile();
  const { toast } = useToast();

  // Smooth auto-expand for multi-line inputs up to 180px
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [text]);

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    const fileToUpload = files[0];
    try {
      const res = await uploadFile.mutateAsync({ file: fileToUpload, scope: 'organization' });
      setAttachedFiles((prev) => [...prev, res.data]);
      toast.success('Document Attached', `${fileToUpload.name} uploaded for RAG context.`);
    } catch (err: any) {
      toast.error('Upload Failed', err?.message || 'Could not upload document');
    } finally {
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const removeFile = (fileId: string) => {
    setAttachedFiles((prev) => prev.filter((f) => f.id !== fileId));
  };

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if ((!text.trim() && attachedFiles.length === 0) || isStreaming || disabled) return;

    const fileIds = attachedFiles.map((f) => f.id);
    onSend(text.trim(), fileIds.length > 0 ? fileIds : undefined);

    setText('');
    setAttachedFiles([]);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const canSubmit = text.trim().length > 0 || attachedFiles.length > 0;

  return (
    <div className="w-full px-4 pb-6 pt-2 bg-background/80 backdrop-blur-md sticky bottom-0 z-10">
      {/* Hidden File Input */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileSelect}
        className="hidden"
        accept=".pdf,.txt,.md,.csv,.json,.docx"
      />

      <form
        onSubmit={handleSubmit}
        className={cn(
          'max-w-[680px] mx-auto flex flex-col bg-background border rounded-[28px] px-5 py-4 transition-all duration-200 ease-out shadow-sm',
          isFocused
            ? 'border-primary/25 shadow-md ring-1 ring-primary/10'
            : 'border-border/60 hover:border-border/80 hover:shadow'
        )}
      >
        {/* Attachment Chips */}
        {attachedFiles.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pb-3 mb-1">
            {attachedFiles.map((file) => (
              <div
                key={file.id}
                className="flex items-center gap-1.5 bg-muted/50 border border-border/40 rounded-full pl-3 pr-1.5 py-1 text-xs text-foreground animate-fade-in"
              >
                <FileText className="h-3 w-3 text-muted-foreground shrink-0" />
                <span className="truncate max-w-[140px] font-medium text-[13px]">
                  {file.original_filename}
                </span>
                <button
                  type="button"
                  onClick={() => removeFile(file.id)}
                  className="text-muted-foreground hover:text-foreground rounded-full p-0.5 hover:bg-muted transition-colors"
                >
                  <X className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Input Row */}
        <div className="flex items-end gap-3">
          {/* Paperclip Upload */}
          <Button
            type="button"
            variant="ghost"
            size="icon"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || uploadFile.isPending}
            className="h-9 w-9 rounded-full text-muted-foreground hover:text-foreground hover:bg-muted/80 transition-colors shrink-0 mb-0.5"
            title="Attach document"
          >
            {uploadFile.isPending ? (
              <Loader2 className="h-[18px] w-[18px] animate-spin text-primary" />
            ) : (
              <Paperclip className="h-[18px] w-[18px] stroke-[2]" />
            )}
          </Button>

          {/* Text Area */}
          <div className="flex-1 flex items-center min-w-0">
            <textarea
              ref={textareaRef}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={handleKeyDown}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              placeholder="Ask me i'm ready for it"
              rows={1}
              disabled={disabled}
              className="w-full bg-transparent resize-none text-[15px] placeholder:text-muted-foreground/50 min-h-[28px] max-h-[180px] py-1 text-foreground focus:outline-none focus:ring-0 focus:border-none leading-relaxed overflow-y-auto"
            />
          </div>

          {/* Send / Stop Action */}
          <div className="flex items-center shrink-0 mb-0.5">
            {isStreaming ? (
              <Button
                type="button"
                size="icon"
                onClick={onStop}
                variant="ghost"
                className="h-9 w-9 rounded-full bg-muted hover:bg-muted/80 text-foreground transition-all active:scale-95"
                title="Stop generating"
              >
                <Square className="h-3.5 w-3.5 fill-current" />
              </Button>
            ) : (
              <Button
                type="submit"
                size="icon"
                disabled={!canSubmit || disabled}
                className={cn(
                  'h-9 w-9 rounded-full transition-all duration-200 active:scale-95',
                  canSubmit
                    ? 'bg-transparent hover:bg-muted/50'
                    : 'bg-transparent cursor-not-allowed opacity-40'
                )}
              >
                <GeminiSendIcon
                  className={cn(
                    'h-6 w-6',
                    !canSubmit && 'opacity-30 grayscale'
                  )}
                />
              </Button>
            )}
          </div>
        </div>
      </form>

      {/* Gemini-style subtle footer (optional — remove if you want it even cleaner) */}
      <div className="text-center mt-2">
        <span className="text-[11px] text-muted-foreground/40 font-medium">
          BizFlow AI may display inaccurate info
        </span>
      </div>
    </div>
  );
};