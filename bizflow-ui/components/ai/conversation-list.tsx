'use client';

import React from 'react';
import { IConversation } from '@/features/ai/types';
import { MessageSquare, Archive, Trash2, RotateCcw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

interface ConversationListProps {
  conversations?: IConversation[] | { items?: IConversation[] } | any;
  activeId?: string;
  onSelect: (id: string) => void;
  onArchive: (id: string) => void;
  onRestore?: (id: string) => void;
  onDelete: (id: string) => void;
  isLoading?: boolean;
}

export const ConversationList: React.FC<ConversationListProps> = ({
  conversations,
  activeId,
  onSelect,
  onArchive,
  onRestore,
  onDelete,
  isLoading,
}) => {
  // Safely extract conversation items array regardless of backend payload wrapping
  const itemsList: IConversation[] = Array.isArray(conversations)
    ? conversations
    : Array.isArray(conversations?.items)
    ? conversations.items
    : Array.isArray(conversations?.data?.items)
    ? conversations.data.items
    : Array.isArray(conversations?.data)
    ? conversations.data
    : [];

  if (isLoading) {
    return (
      <div className="p-4 text-center text-xs text-muted-foreground animate-pulse">
        Loading conversations...
      </div>
    );
  }

  if (itemsList.length === 0) {
    return (
      <div className="p-4 text-center text-xs text-muted-foreground">
        No conversations found
      </div>
    );
  }

  return (
    <div className="space-y-1">
      {itemsList.map((conv) => {
        const isActive = conv.id === activeId;
        const isArchived = conv.status === 'archived';

        return (
          <div
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            className={`group relative flex items-center justify-between p-3 rounded-lg text-sm cursor-pointer transition-colors ${
              isActive
                ? 'bg-accent text-accent-foreground font-semibold shadow-xs'
                : 'hover:bg-accent/50 text-muted-foreground'
            }`}
          >
            <div className="flex items-center space-x-2.5 overflow-hidden pr-12">
              <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
              <div className="flex flex-col min-w-0">
                <span className="truncate text-xs font-medium leading-tight">
                  {conv.title || 'Untitled Conversation'}
                </span>
                {conv.provider && (
                  <span className="text-[10px] text-muted-foreground uppercase tracking-wider font-mono">
                    {conv.provider}
                  </span>
                )}
              </div>
            </div>

            {/* Hover Actions Bar */}
            <div className="absolute right-2 top-2.5 hidden group-hover:flex items-center space-x-1 bg-card/95 backdrop-blur-xs p-1 rounded-md shadow-xs border border-border/40 z-10">
              {isArchived ? (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6"
                  onClick={(e) => {
                    e.stopPropagation();
                    onRestore?.(conv.id);
                  }}
                  title="Restore conversation"
                >
                  <RotateCcw className="h-3.5 w-3.5 text-muted-foreground hover:text-foreground" />
                </Button>
              ) : (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6"
                  onClick={(e) => {
                    e.stopPropagation();
                    onArchive(conv.id);
                  }}
                  title="Archive conversation"
                >
                  <Archive className="h-3.5 w-3.5 text-muted-foreground hover:text-foreground" />
                </Button>
              )}
              <Button
                variant="ghost"
                size="icon"
                className="h-6 w-6"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(conv.id);
                }}
                title="Delete conversation"
              >
                <Trash2 className="h-3.5 w-3.5 text-destructive" />
              </Button>
            </div>

            {isArchived && (
              <Badge variant="outline" className="text-[10px] px-1.5 py-0 h-4 shrink-0">
                Archived
              </Badge>
            )}
          </div>
        );
      })}
    </div>
  );
};