'use client';

import React, { useState } from 'react';
import { Plus, Search, Archive, Trash2, MessageSquare, RotateCcw, X } from 'lucide-react';
import { IConversation } from '@/features/ai/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface ChatSidebarProps {
  conversations?: IConversation[] | { items?: IConversation[] } | any;
  activeId?: string;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onArchive: (id: string) => void;
  onRestore?: (id: string) => void;
  onDelete: (id: string) => void;
  includeArchived: boolean;
  setIncludeArchived: (val: boolean) => void;
  isLoading?: boolean;
}

export const ChatSidebar: React.FC<ChatSidebarProps> = ({
  conversations,
  activeId,
  onSelect,
  onNewChat,
  onArchive,
  onRestore,
  onDelete,
  includeArchived,
  setIncludeArchived,
  isLoading,
}) => {
  const [search, setSearch] = useState('');

  const conversationItems: IConversation[] = Array.isArray(conversations)
    ? conversations
    : Array.isArray(conversations?.items)
    ? conversations.items
    : Array.isArray(conversations?.data?.items)
    ? conversations.data.items
    : Array.isArray(conversations?.data)
    ? conversations.data
    : [];

  const filteredConversations = conversationItems.filter((c) =>
    (c?.title || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="w-72 h-full border-r border-border/30 bg-background flex flex-col shrink-0">
      {/* ═══════════════════════════════════════════════════════════════════
          Top Actions — minimal, flat, no heavy button
          ═══════════════════════════════════════════════════════════════════ */}
      <div className="px-3 pt-4 pb-2 space-y-3">
        <Button
          onClick={onNewChat}
          variant="outline"
          className="w-full justify-start gap-2.5 h-10 rounded-xl border-border/50 bg-transparent hover:bg-muted/60 text-foreground font-medium text-sm transition-colors"
        >
          <Plus className="h-4 w-4 text-muted-foreground" />
          <span>New chat</span>
        </Button>

        {/* Minimal Search */}
        <div className="relative group">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground/50 transition-colors group-focus-within:text-muted-foreground" />
          <Input
            placeholder="Search chats..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 pr-8 text-sm h-9 rounded-xl bg-muted/30 border-transparent hover:bg-muted/50 focus:bg-muted/50 focus:border-border/40 transition-all placeholder:text-muted-foreground/40"
          />
          {search && (
            <button
              onClick={() => setSearch('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground/40 hover:text-muted-foreground transition-colors"
            >
              <X className="h-3 w-3" />
            </button>
          )}
        </div>

        {/* Subtle Archived Toggle */}
        <button
          onClick={() => setIncludeArchived(!includeArchived)}
          className={cn(
            'w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-colors',
            includeArchived
              ? 'text-primary bg-primary/5'
              : 'text-muted-foreground/60 hover:text-muted-foreground hover:bg-muted/30'
          )}
        >
          <span>{includeArchived ? 'Showing all chats' : 'Active chats only'}</span>
          <span
            className={cn(
              'h-1.5 w-1.5 rounded-full transition-colors',
              includeArchived ? 'bg-primary' : 'bg-muted-foreground/20'
            )}
          />
        </button>
      </div>

      {/* ═══════════════════════════════════════════════════════════════════
          Conversation List — clean, flat, minimal active state
          ═══════════════════════════════════════════════════════════════════ */}
      <div className="flex-1 overflow-y-auto px-2 pb-4 space-y-0.5">
        {isLoading ? (
          <div className="px-3 py-8 text-center">
            <div className="flex gap-1 justify-center mb-2">
              <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground/20 animate-bounce [animation-delay:-0.3s]" />
              <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground/20 animate-bounce [animation-delay:-0.15s]" />
              <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground/20 animate-bounce" />
            </div>
            <span className="text-[11px] text-muted-foreground/40">Loading history...</span>
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className="px-3 py-8 text-center">
            <MessageSquare className="h-5 w-5 text-muted-foreground/20 mx-auto mb-2" />
            <p className="text-[11px] text-muted-foreground/40">
              {search ? 'No matching conversations' : 'No conversations yet'}
            </p>
          </div>
        ) : (
          filteredConversations.map((conv) => {
            const isActive = conv.id === activeId;
            const isArchived = conv.status === 'archived';

            return (
              <div
                key={conv.id}
                onClick={() => onSelect(conv.id)}
                className={cn(
                  'group relative flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm cursor-pointer transition-all duration-150',
                  isActive
                    ? 'bg-muted/60 text-foreground'
                    : 'hover:bg-muted/40 text-muted-foreground'
                )}
              >
                {/* Active left accent bar */}
                {isActive && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-full bg-primary/80" />
                )}

                {/* Icon */}
                <MessageSquare
                  className={cn(
                    'h-3.5 w-3.5 shrink-0 transition-colors',
                    isActive ? 'text-foreground/70' : 'text-muted-foreground/40'
                  )}
                />

                {/* Text Content */}
                <div className="flex-1 min-w-0 flex flex-col">
                  <span
                    className={cn(
                      'truncate text-[13px] leading-tight',
                      isActive ? 'font-medium text-foreground' : 'font-normal'
                    )}
                  >
                    {conv.title || 'Untitled Conversation'}
                  </span>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    {conv.provider && (
                      <span className="text-[10px] text-muted-foreground/40 uppercase tracking-wider font-mono">
                        {conv.provider}
                      </span>
                    )}
                    {isArchived && (
                      <Badge
                        variant="outline"
                        className="text-[9px] px-1 py-0 h-3.5 border-border/30 text-muted-foreground/40 font-normal"
                      >
                        Archived
                      </Badge>
                    )}
                  </div>
                </div>

                {/* Hover Actions — subtle ghost icons */}
                <div
                  className={cn(
                    'flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity',
                    isActive && 'opacity-100'
                  )}
                >
                  {isArchived ? (
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6 rounded-md hover:bg-muted text-muted-foreground/50 hover:text-foreground"
                      onClick={(e) => {
                        e.stopPropagation();
                        onRestore?.(conv.id);
                      }}
                      title="Restore"
                    >
                      <RotateCcw className="h-3 w-3" />
                    </Button>
                  ) : (
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6 rounded-md hover:bg-muted text-muted-foreground/50 hover:text-foreground"
                      onClick={(e) => {
                        e.stopPropagation();
                        onArchive(conv.id);
                      }}
                      title="Archive"
                    >
                      <Archive className="h-3 w-3" />
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6 rounded-md hover:bg-muted text-muted-foreground/50 hover:text-destructive"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(conv.id);
                    }}
                    title="Delete"
                  >
                    <Trash2 className="h-3 w-3" />
                  </Button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};