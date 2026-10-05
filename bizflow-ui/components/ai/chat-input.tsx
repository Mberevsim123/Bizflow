"use client";

import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { isAxiosError } from "axios";
import {
  Check,
  FileText,
  Loader2,
  Paperclip,
  Plus,
  Square,
  Upload,
  X,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useUploadChatAttachment } from "@/features/ai/hooks";
import type { IAIFileResponse } from "@/features/ai/types";
import { useToast } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";

interface ChatInputProps {
  onSend: (message: string, fileIds?: string[]) => void;
  isStreaming: boolean;
  onStop?: () => void;
  disabled?: boolean;
}

type AttachmentStatus = "ready" | "uploading" | "uploaded" | "error";

interface LocalAttachment {
  localId: string;
  file: File;
  status: AttachmentStatus;
  uploadedFile?: IAIFileResponse;
  error?: string;
}

const ACCEPTED_FILE_EXTENSIONS = [
  ".pdf",
  ".txt",
  ".md",
  ".csv",
  ".json",
  ".docx",
] as const;

const FILE_INPUT_ACCEPT = ACCEPTED_FILE_EXTENSIONS.join(",");

const FILE_ONLY_DEFAULT_PROMPT = "Please review the attached file.";

function GeminiSendIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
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

function createLocalAttachment(file: File): LocalAttachment {
  const localId =
    typeof crypto !== "undefined" &&
    typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `${file.name}-${file.size}-${file.lastModified}-${Date.now()}-${Math.random()}`;

  return {
    localId,
    file,
    status: "ready",
  };
}

function getFileExtension(filename: string): string {
  const dotIndex = filename.lastIndexOf(".");
  return dotIndex >= 0 ? filename.slice(dotIndex).toLowerCase() : "";
}

function isSupportedFile(file: File): boolean {
  return ACCEPTED_FILE_EXTENSIONS.includes(
    getFileExtension(file.name) as (typeof ACCEPTED_FILE_EXTENSIONS)[number]
  );
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;

  const kilobytes = bytes / 1024;
  if (kilobytes < 1024) return `${kilobytes.toFixed(kilobytes >= 10 ? 0 : 1)} KB`;

  const megabytes = kilobytes / 1024;
  return `${megabytes.toFixed(megabytes >= 10 ? 0 : 1)} MB`;
}

function cleanUploadErrorMessage(message: string): string {
  return message
    .replace(/^Failed processing file [0-9a-f-]+:\s*/i, "")
    .trim();
}

function getUploadErrorMessage(error: unknown): string {
  if (isAxiosError(error)) {
    const responseData = error.response?.data;

    if (typeof responseData === "string" && responseData.trim()) {
      return cleanUploadErrorMessage(responseData);
    }

    if (responseData && typeof responseData === "object") {
      const data = responseData as {
        detail?: unknown;
        message?: unknown;
      };

      if (typeof data.detail === "string" && data.detail.trim()) {
        return cleanUploadErrorMessage(data.detail);
      }

      if (typeof data.message === "string" && data.message.trim()) {
        return cleanUploadErrorMessage(data.message);
      }

      if (Array.isArray(data.detail) && data.detail.length > 0) {
        const firstError = data.detail[0];

        if (
          firstError &&
          typeof firstError === "object" &&
          "msg" in firstError &&
          typeof firstError.msg === "string"
        ) {
          return cleanUploadErrorMessage(firstError.msg);
        }
      }
    }

    if (error.message) {
      return cleanUploadErrorMessage(error.message);
    }
  }

  if (error instanceof Error && error.message) {
    return cleanUploadErrorMessage(error.message);
  }

  return "Could not upload the attachment.";
}

export const ChatInput: React.FC<ChatInputProps> = ({
  onSend,
  isStreaming,
  onStop,
  disabled = false,
}) => {
  const { toast } = useToast();
  const uploadChatAttachment = useUploadChatAttachment();

  const [text, setText] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  const [attachmentMenuOpen, setAttachmentMenuOpen] = useState(false);
  const [pasteDialogOpen, setPasteDialogOpen] = useState(false);
  const [pastedText, setPastedText] = useState("");
  const [attachments, setAttachments] = useState<LocalAttachment[]>([]);
  const [isPreparingSend, setIsPreparingSend] = useState(false);

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const attachmentMenuRef = useRef<HTMLDivElement>(null);

  // Composer sizing

  useEffect(() => {
    const textarea = textareaRef.current;

    if (!textarea) {
      return;
    }

    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 140)}px`;
  }, [text]);

  // Attachment menu lifecycle

  useEffect(() => {
    if (!attachmentMenuOpen) {
      return;
    }

    const handleOutsideClick = (event: MouseEvent) => {
      const target = event.target as Node;

      if (
        attachmentMenuRef.current &&
        !attachmentMenuRef.current.contains(target)
      ) {
        setAttachmentMenuOpen(false);
      }
    };

    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setAttachmentMenuOpen(false);
      }
    };

    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [attachmentMenuOpen]);

  // Attachment selection

  const addFiles = useCallback(
    (files: File[]) => {
      if (files.length === 0) {
        return;
      }

      const supportedFiles = files.filter(isSupportedFile);
      const unsupportedFiles = files.filter((file) => !isSupportedFile(file));

      if (unsupportedFiles.length > 0) {
        toast.error(
          "Unsupported file",
          `Supported formats: ${ACCEPTED_FILE_EXTENSIONS.join(", ")}`
        );
      }

      if (supportedFiles.length === 0) {
        return;
      }

      setAttachments((current) => {
        const existingKeys = new Set(
          current.map(
            ({ file }) => `${file.name}:${file.size}:${file.lastModified}`
          )
        );

        const additions = supportedFiles
          .filter((file) => {
            const key = `${file.name}:${file.size}:${file.lastModified}`;
            return !existingKeys.has(key);
          })
          .map(createLocalAttachment);

        return [...current, ...additions];
      });
    },
    [toast]
  );

  const handleFileSelect = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      const selectedFiles = Array.from(event.target.files ?? []);

      // Selection is local-only. No request is made until the user submits.
      addFiles(selectedFiles);

      event.target.value = "";
      setAttachmentMenuOpen(false);
      textareaRef.current?.focus();
    },
    [addFiles]
  );

  const openSystemFilePicker = useCallback(() => {
    setAttachmentMenuOpen(false);
    fileInputRef.current?.click();
  }, []);

  // Paste text attachment

  const openPasteDialog = useCallback(() => {
    setAttachmentMenuOpen(false);
    setPasteDialogOpen(true);
  }, []);

  const closePasteDialog = useCallback(() => {
    setPasteDialogOpen(false);
    setPastedText("");
  }, []);

  const handleAddPastedText = useCallback(() => {
    const content = pastedText.trim();

    if (!content) {
      return;
    }

    const timestamp = new Date().toISOString().replace(/[:.]/g, "-");

    const file = new File([content], `pasted-text-${timestamp}.txt`, {
      type: "text/plain",
    });

    addFiles([file]);
    closePasteDialog();
    textareaRef.current?.focus();
  }, [addFiles, closePasteDialog, pastedText]);

  // Attachment management

  const removeAttachment = useCallback(
    (localId: string) => {
      if (isPreparingSend) {
        return;
      }

      setAttachments((current) =>
        current.filter((attachment) => attachment.localId !== localId)
      );
    },
    [isPreparingSend]
  );

  // Send-time upload

  const uploadAttachment = useCallback(
    async (attachment: LocalAttachment): Promise<IAIFileResponse> => {
      // Reuse a successful partial upload when the user retries sending.
      if (attachment.uploadedFile) {
        return attachment.uploadedFile;
      }

      setAttachments((current) =>
        current.map((item) =>
          item.localId === attachment.localId
            ? {
                ...item,
                status: "uploading",
                error: undefined,
              }
            : item
        )
      );

      try {
        const response = await uploadChatAttachment.mutateAsync(
          attachment.file
        );

        const uploadedFile = response.data;

        if (!uploadedFile?.id) {
          throw new Error("The upload completed without returning a file ID.");
        }

        setAttachments((current) =>
          current.map((item) =>
            item.localId === attachment.localId
              ? {
                  ...item,
                  status: "uploaded",
                  uploadedFile,
                  error: undefined,
                }
              : item
          )
        );

        return uploadedFile;
      } catch (error: unknown) {
        const errorMessage = getUploadErrorMessage(error);

        setAttachments((current) =>
          current.map((item) =>
            item.localId === attachment.localId
              ? {
                  ...item,
                  status: "error",
                  error: errorMessage,
                }
              : item
          )
        );

        throw new Error(errorMessage);
      }
    },
    [uploadChatAttachment]
  );

  // Submission

  const handleSubmit = useCallback(
    async (event?: React.FormEvent) => {
      event?.preventDefault();

      const typedMessage = text.trim();
      const hasAttachments = attachments.length > 0;

      if (
        (!typedMessage && !hasAttachments) ||
        isStreaming ||
        disabled ||
        isPreparingSend
      ) {
        return;
      }

      // Backend requires a non-empty message for file-only submissions.
      const message = typedMessage || FILE_ONLY_DEFAULT_PROMPT;

      setIsPreparingSend(true);

      try {
        const uploadedFiles: IAIFileResponse[] = [];

        // Upload only on Send; successful partial uploads are reusable on retry.
        for (const attachment of attachments) {
          const uploaded = await uploadAttachment(attachment);
          uploadedFiles.push(uploaded);
        }

        const fileIds = uploadedFiles.map((file) => file.id);

        onSend(message, fileIds.length > 0 ? fileIds : undefined);

        setText("");
        setAttachments([]);
        setAttachmentMenuOpen(false);

        if (textareaRef.current) {
          textareaRef.current.style.height = "auto";
        }
      } catch (error: unknown) {
        const errorMessage =
          error instanceof Error
            ? error.message
            : "One or more attachments could not be uploaded.";

        toast.error("Attachment upload failed", errorMessage);

        // Keep the draft and attachments so the user can retry.
      } finally {
        setIsPreparingSend(false);
      }
    },
    [
      attachments,
      disabled,
      isPreparingSend,
      isStreaming,
      onSend,
      text,
      toast,
      uploadAttachment,
    ]
  );

  // Keyboard behavior

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        void handleSubmit();
      }
    },
    [handleSubmit]
  );

  // Derived state

  const hasAttachments = attachments.length > 0;

  const hasUploadInProgress = attachments.some(
    (attachment) => attachment.status === "uploading"
  );

  const canSubmit = useMemo(
    () =>
      (text.trim().length > 0 || hasAttachments) &&
      !disabled &&
      !isStreaming &&
      !isPreparingSend,
    [disabled, hasAttachments, isPreparingSend, isStreaming, text]
  );

  const composerDisabled = disabled || isPreparingSend;

  // Render

  return (
    <>
      <div className="sticky bottom-0 z-10 w-full bg-background/80 px-3 pb-3 pt-1 backdrop-blur-md md:px-4 md:pb-5 md:pt-2">
        <input
          ref={fileInputRef}
          type="file"
          multiple
          onChange={handleFileSelect}
          className="hidden"
          accept={FILE_INPUT_ACCEPT}
        />

        <form
          onSubmit={(event) => {
            void handleSubmit(event);
          }}
          className={cn(
            "mx-auto flex w-[94%] flex-col border bg-background shadow-sm",
            "rounded-2xl px-3.5 py-2.5 transition-all duration-200 ease-out",
            "md:w-full md:max-w-[640px] md:rounded-[24px] md:px-5 md:py-3",
            isFocused
              ? "border-primary/25 shadow-md ring-1 ring-primary/10"
              : "border-border/60 hover:border-border/80 hover:shadow"
          )}
        >
          {attachments.length > 0 && (
            <div className="mb-1 flex flex-wrap items-stretch gap-2 border-b border-border/30 pb-3">
              {attachments.map((attachment) => (
                <div
                  key={attachment.localId}
                  className={cn(
                    "group flex max-w-full items-center gap-2 rounded-xl border px-2.5 py-2",
                    "bg-muted/30 transition-colors",
                    attachment.status === "error"
                      ? "border-destructive/30 bg-destructive/5"
                      : "border-border/50"
                  )}
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-background">
                    {attachment.status === "uploading" ? (
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                    ) : attachment.status === "uploaded" ? (
                      <Check className="h-4 w-4 text-foreground" />
                    ) : (
                      <FileText className="h-4 w-4 text-muted-foreground" />
                    )}
                  </div>

                  <div className="min-w-0">
                    <p className="max-w-[150px] truncate text-xs font-medium text-foreground md:max-w-[210px]">
                      {attachment.file.name}
                    </p>

                    <p
                      className={cn(
                        "mt-0.5 max-w-[150px] truncate text-[10px] md:max-w-[210px]",
                        attachment.status === "error"
                          ? "text-destructive"
                          : "text-muted-foreground"
                      )}
                      title={attachment.error}
                    >
                      {attachment.status === "error"
                        ? attachment.error ?? "Upload failed"
                        : attachment.status === "uploading"
                          ? "Uploading…"
                          : attachment.status === "uploaded"
                            ? "Ready"
                            : formatFileSize(attachment.file.size)}
                    </p>
                  </div>

                  <button
                    type="button"
                    aria-label={`Remove ${attachment.file.name}`}
                    title="Remove attachment"
                    disabled={composerDisabled}
                    onClick={() => removeAttachment(attachment.localId)}
                    className={cn(
                      "ml-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full",
                      "text-muted-foreground transition-colors",
                      "hover:bg-muted hover:text-foreground",
                      "disabled:cursor-not-allowed disabled:opacity-40"
                    )}
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-end gap-2 md:gap-3">
            <div ref={attachmentMenuRef} className="relative shrink-0">
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label="Add attachment"
                aria-expanded={attachmentMenuOpen}
                onClick={() => setAttachmentMenuOpen((open) => !open)}
                disabled={disabled || isPreparingSend || isStreaming}
                className={cn(
                  "h-8 w-8 rounded-full text-muted-foreground transition-colors",
                  "hover:bg-muted/80 hover:text-foreground",
                  "md:h-9 md:w-9",
                  attachmentMenuOpen && "bg-muted text-foreground"
                )}
                title="Add attachment"
              >
                {isPreparingSend || hasUploadInProgress ? (
                  <Loader2 className="h-4 w-4 animate-spin text-primary md:h-[18px] md:w-[18px]" />
                ) : (
                  <Plus className="h-4 w-4 stroke-[2] md:h-[18px] md:w-[18px]" />
                )}
              </Button>

              {attachmentMenuOpen && (
                <div
                  role="menu"
                  className={cn(
                    "absolute bottom-11 left-0 z-50 w-64 overflow-hidden rounded-2xl",
                    "border border-border/70 bg-popover p-1.5 text-popover-foreground",
                    "shadow-xl"
                  )}
                >
                  <button
                    type="button"
                    role="menuitem"
                    onClick={openSystemFilePicker}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors hover:bg-muted"
                  >
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-muted/70">
                      <Upload className="h-4 w-4" />
                    </div>

                    <div className="min-w-0">
                      <p className="text-sm font-medium">Upload files</p>
                      <p className="mt-0.5 truncate text-[11px] text-muted-foreground">
                        PDF, DOCX, TXT, CSV, JSON and Markdown
                      </p>
                    </div>
                  </button>

                  <button
                    type="button"
                    role="menuitem"
                    onClick={openPasteDialog}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors hover:bg-muted"
                  >
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-muted/70">
                      <FileText className="h-4 w-4" />
                    </div>

                    <div>
                      <p className="text-sm font-medium">Paste text</p>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">
                        Add notes or document text
                      </p>
                    </div>
                  </button>
                </div>
              )}
            </div>

            <div className="flex min-w-0 flex-1 items-center">
              <textarea
                ref={textareaRef}
                value={text}
                onChange={(event) => setText(event.target.value)}
                onKeyDown={handleKeyDown}
                onFocus={() => setIsFocused(true)}
                onBlur={() => setIsFocused(false)}
                placeholder={
                  hasAttachments
                    ? "Ask something about your attachment…"
                    : "Ask me anything..."
                }
                rows={1}
                disabled={composerDisabled}
                className={cn(
                  "min-h-[24px] max-h-[120px] w-full resize-none overflow-y-auto bg-transparent",
                  "py-0.5 text-[15px] leading-relaxed text-foreground",
                  "placeholder:text-muted-foreground/50",
                  "focus:border-none focus:outline-none focus:ring-0",
                  "disabled:cursor-not-allowed disabled:opacity-70",
                  "md:max-h-[140px] md:py-1 md:text-[15px]"
                )}
              />
            </div>

            <div className="flex shrink-0 items-center">
              {isStreaming ? (
                <Button
                  type="button"
                  size="icon"
                  onClick={onStop}
                  variant="ghost"
                  className="h-8 w-8 rounded-full bg-muted text-foreground transition-all hover:bg-muted/80 active:scale-95 md:h-9 md:w-9"
                  title="Stop generating"
                >
                  <Square className="h-3 w-3 fill-current md:h-3.5 md:w-3.5" />
                </Button>
              ) : (
                <Button
                  type="submit"
                  size="icon"
                  aria-label={
                    isPreparingSend ? "Preparing message" : "Send message"
                  }
                  disabled={!canSubmit}
                  className={cn(
                    "h-8 w-8 rounded-full bg-transparent transition-all duration-200 active:scale-95",
                    "md:h-9 md:w-9",
                    canSubmit
                      ? "hover:bg-muted/50"
                      : "cursor-not-allowed opacity-40"
                  )}
                >
                  {isPreparingSend ? (
                    <Loader2 className="h-5 w-5 animate-spin text-primary md:h-6 md:w-6" />
                  ) : (
                    <GeminiSendIcon
                      className={cn(
                        "h-5 w-5 md:h-6 md:w-6",
                        !canSubmit && "grayscale opacity-30"
                      )}
                    />
                  )}
                </Button>
              )}
            </div>
          </div>
        </form>

        <div className="mt-1.5 text-center md:mt-2">
          <span className="text-[10px] font-medium text-muted-foreground/40 md:text-[11px]">
            BizFlow AI may display inaccurate info
          </span>
        </div>
      </div>

      {pasteDialogOpen && (
        <div
          className="fixed inset-0 z-[70] flex items-center justify-center bg-black/40 p-4 backdrop-blur-[2px]"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              closePasteDialog();
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="paste-text-title"
            className="w-full max-w-lg rounded-2xl border border-border/70 bg-background p-4 shadow-2xl md:p-5"
          >
            <div className="mb-4 flex items-start justify-between gap-4">
              <div>
                <h2
                  id="paste-text-title"
                  className="text-base font-semibold text-foreground"
                >
                  Add text
                </h2>

                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  Paste notes, document content, or other text to attach to your
                  conversation.
                </p>
              </div>

              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={closePasteDialog}
                className="h-8 w-8 shrink-0 rounded-full"
                aria-label="Close"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>

            <textarea
              autoFocus
              value={pastedText}
              onChange={(event) => setPastedText(event.target.value)}
              placeholder="Paste text here…"
              rows={9}
              className={cn(
                "w-full resize-y rounded-xl border border-border/70 bg-muted/20 px-3 py-3",
                "text-sm leading-6 text-foreground",
                "placeholder:text-muted-foreground/60",
                "focus:border-primary/40 focus:outline-none focus:ring-2 focus:ring-primary/10"
              )}
            />

            <div className="mt-4 flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={closePasteDialog}>
                Cancel
              </Button>

              <Button
                type="button"
                onClick={handleAddPastedText}
                disabled={!pastedText.trim()}
              >
                <Paperclip className="mr-2 h-4 w-4" />
                Attach text
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
