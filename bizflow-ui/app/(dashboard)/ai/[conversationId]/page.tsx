'use client';

import React, { useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { AIChatConsole } from '@/components/ai';
import { useConversation } from '@/features/ai/hooks';
import { Button } from '@/components/ui/button';
import { ArrowLeft, AlertCircle } from 'lucide-react';

export default function ConversationDetailPage() {
  const params = useParams();
  const router = useRouter();
  const conversationId = params?.conversationId as string;

  const { data: convData, isLoading, isError, error } = useConversation(conversationId, {
    enabled: !!conversationId,
  });

  if (isLoading) {
    return (
      <div className="h-[calc(100vh-4rem)] flex items-center justify-center bg-background">
        <div className="flex flex-col items-center space-y-3">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-sm text-muted-foreground">Loading conversation context...</p>
        </div>
      </div>
    );
  }

  if (isError || !convData?.data) {
    return (
      <div className="h-[calc(100vh-4rem)] flex items-center justify-center bg-background p-6">
        <div className="max-w-md w-full bg-card border rounded-lg p-6 text-center space-y-4 shadow-sm">
          <div className="h-12 w-12 rounded-full bg-destructive/10 text-destructive flex items-center justify-center mx-auto">
            <AlertCircle className="h-6 w-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold">Conversation Not Found</h2>
            <p className="text-xs text-muted-foreground mt-1">
              {(error as Error)?.message || "The requested conversation does not exist or you don't have access to it."}
            </p>
          </div>
          <Button onClick={() => router.push('/ai')} className="w-full flex items-center justify-center gap-2">
            <ArrowLeft className="h-4 w-4" />
            <span>Return to AI Workspace</span>
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] bg-background">
      <AIChatConsole />
    </div>
  );
}