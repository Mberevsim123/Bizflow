"use client";

import {
  useEffect,
} from "react";

import {
  useParams,
  useRouter,
} from "next/navigation";

import {
  AlertCircle,
  ArrowLeft,
} from "lucide-react";

import { useConversation } from "@/features/ai/hooks";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export default function ConversationDetailPage() {
  const params =
    useParams<{
      conversationId: string;
    }>();

  const router =
    useRouter();

  const conversationId =
    params?.conversationId;

  const {
    data: conversationData,
    isPending,
    isError,
    error,
  } = useConversation(
    conversationId ?? "",
    {
      enabled:
        Boolean(
          conversationId
        ),
    }
  );

  const conversation =
    conversationData?.data;

  useEffect(() => {
    if (
      !conversationId ||
      isPending ||
      isError ||
      !conversation
    ) {
      return;
    }

    const params =
      new URLSearchParams({
        tab: "chat",
        conversation_id:
          conversationId,
      });

    router.replace(
      `/ai?${params.toString()}`
    );
  }, [
    conversation,
    conversationId,
    isError,
    isPending,
    router,
  ]);

  if (
    !conversationId ||
    isPending
  ) {
    return (
      <div className="flex min-h-[50vh] flex-1 items-center justify-center p-6">
        <div className="flex flex-col items-center gap-3 text-center">
          <div className="h-7 w-7 animate-spin rounded-full border-2 border-muted border-t-primary" />

          <p className="text-sm text-muted-foreground">
            Loading conversation…
          </p>
        </div>
      </div>
    );
  }

  if (
    isError ||
    !conversation
  ) {
    const errorMessage =
      error instanceof Error
        ? error.message
        : "The requested conversation does not exist or you do not have access to it.";

    return (
      <div className="flex min-h-[50vh] flex-1 items-center justify-center p-4 md:p-6">
        <div
          className={cn(
            "w-full max-w-sm rounded-2xl border border-border/50 bg-card p-6 text-center shadow-sm",
            "space-y-5"
          )}
        >
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-destructive/10 text-destructive">
            <AlertCircle className="h-5 w-5" />
          </div>

          <div className="space-y-1.5">
            <h1 className="text-base font-semibold text-foreground md:text-lg">
              Conversation not
              found
            </h1>

            <p className="text-sm leading-6 text-muted-foreground">
              {errorMessage}
            </p>
          </div>

          <Button
            type="button"
            onClick={() =>
              router.push(
                "/ai?tab=chat"
              )
            }
            className="h-9 w-full gap-2"
          >
            <ArrowLeft className="h-4 w-4" />

            <span>
              Return to AI
              workspace
            </span>
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-[50vh] flex-1 items-center justify-center">
      <div className="h-7 w-7 animate-spin rounded-full border-2 border-muted border-t-primary" />
    </div>
  );
}