import { useState, useCallback, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { generateUUID } from '@/lib/utils';
import { aiApi, FileQueryParams } from './api';
import { AI_QUERY_KEYS } from './constants';
import type {
  IConversationCreateRequest,
  IConversationUpdateRequest,
  IChatRequest,
  IAIConfigCreateRequest,
  IAIConfigUpdateRequest,
  IToolConfirmationRequest,
  IQueryRequest,
  IKnowledgeBaseCreateRequest,
  IMessage,
  AIProvider,
  StreamChunkPayload,
} from './types';

// ==========================================
// Queries
// ==========================================

export function useActiveConversations(params?: { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.activeConversations?.(params) ?? ['ai', 'conversations', 'active', params],
    queryFn: () => aiApi.getActiveConversations(params),
  });
}

export function useConversations(params?: {
  page?: number;
  page_size?: number;
  include_archived?: boolean;
  include_deleted?: boolean;
  search?: string;
  sort_by?: string;
  sort_desc?: boolean;
}) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.conversations(params),
    queryFn: () => aiApi.getConversations(params),
  });
}

export function useConversation(id: string, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.conversation(id),
    queryFn: () => aiApi.getConversation(id),
    enabled: !!id && (options?.enabled ?? true),
  });
}

export function useMessages(
  conversationId: string,
  params?: { page?: number; page_size?: number; role?: string },
  options?: { enabled?: boolean }
) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.messages(conversationId, params),
    queryFn: () => aiApi.getMessages(conversationId, params),
    enabled: !!conversationId && (options?.enabled ?? true),
  });
}

export function useAIFiles(params?: FileQueryParams) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.files(params),
    queryFn: () => aiApi.getFiles(params),
  });
}

export function useKnowledgeBases() {
  return useQuery({
    queryKey: AI_QUERY_KEYS.knowledgeBases(),
    queryFn: () => aiApi.getKnowledgeBases(),
  });
}

export function useAIConfigs(params?: { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.configs(params),
    queryFn: () => aiApi.getConfigs(params),
  });
}

export function useAIUsage(params?: {
  page?: number;
  page_size?: number;
  user_filter?: string;
  provider?: string;
  start_date?: string;
  end_date?: string;
}) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.usage(params),
    queryFn: () => aiApi.getUsage(params),
  });
}

export function useAIUsageSummary(params?: { start_date?: string; end_date?: string }) {
  return useQuery({
    queryKey: AI_QUERY_KEYS.usageSummary(params),
    queryFn: () => aiApi.getUsageSummary(params),
  });
}

export function useAITools() {
  return useQuery({
    queryKey: AI_QUERY_KEYS.tools(),
    queryFn: () => aiApi.listTools(),
  });
}

export function useAIHealth() {
  return useQuery({
    queryKey: AI_QUERY_KEYS.health(),
    queryFn: () => aiApi.checkHealth(),
  });
}

// ==========================================
// Mutations
// ==========================================

export function useCreateConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IConversationCreateRequest) => aiApi.createConversation(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
    },
  });
}

export function useUpdateConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: IConversationUpdateRequest }) =>
      aiApi.updateConversation(id, payload),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversation(id) });
    },
  });
}

export function useArchiveConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => aiApi.archiveConversation(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversation(id) });
    },
  });
}

export function useRestoreConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => aiApi.restoreConversation(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversation(id) });
    },
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, hardDelete }: { id: string; hardDelete?: boolean }) =>
      aiApi.deleteConversation(id, hardDelete),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
    },
  });
}

export function useSendChat() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IChatRequest) => aiApi.sendChat(payload),
    onSuccess: (res) => {
      const convId = res.data?.conversation_id;
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
      if (convId) {
        queryClient.invalidateQueries({
          queryKey: AI_QUERY_KEYS.messages(convId),
        });
        queryClient.invalidateQueries({
          queryKey: AI_QUERY_KEYS.conversation(convId),
        });
      }
    },
  });
}

export function useUploadFile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      file,
      scope = 'organization',
      knowledgeBaseId,
    }: {
      file: File;
      scope?: 'organization' | 'user' | 'conversation';
      knowledgeBaseId?: string;
    }) => aiApi.uploadFile(file, scope, knowledgeBaseId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.files() });
    },
  });
}

export function useDeleteFile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => aiApi.deleteFile(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.files() });
    },
  });
}

export function useCreateKnowledgeBase() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IKnowledgeBaseCreateRequest) => aiApi.createKnowledgeBase(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.knowledgeBases() });
    },
  });
}

export function useQueryBusiness() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IQueryRequest) => aiApi.queryBusiness(payload),
    onSuccess: (res) => {
      if (res.data?.conversation_id) {
        queryClient.invalidateQueries({
          queryKey: AI_QUERY_KEYS.conversation(res.data.conversation_id),
        });
      }
    },
  });
}

export function useCreateAIConfig() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IAIConfigCreateRequest) => aiApi.createConfig(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.configs() });
    },
  });
}

export function useUpdateAIConfig() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: IAIConfigUpdateRequest }) =>
      aiApi.updateConfig(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.configs() });
    },
  });
}

export function useDeleteAIConfig() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => aiApi.deleteConfig(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.configs() });
    },
  });
}

export function useConfirmTool() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IToolConfirmationRequest) => aiApi.confirmTool(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
    },
  });
}

// ==========================================
// Custom Real-Time SSE Streaming Hook
// ==========================================

export function useAIChatStream(initialConversationId?: string) {
  const [activeConversationId, setActiveConversationId] = useState<string | undefined>(
    initialConversationId
  );
  const [messages, setMessages] = useState<IMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const activeConvRef = useRef<string | undefined>(activeConversationId);
  activeConvRef.current = activeConversationId;

  const abortControllerRef = useRef<AbortController | null>(null);
  const queryClient = useQueryClient();

  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  const sendMessage = useCallback(
    async (
      messageText: string,
      options?: {
        provider?: AIProvider;
        fileIds?: string[];
        context?: Record<string, any>;
      }
    ) => {
      if (isStreaming) stopStreaming();

      setIsStreaming(true);
      setError(null);

      const abortController = new AbortController();
      abortControllerRef.current = abortController;

      const userMsgId = generateUUID();
      const currentConvId = activeConvRef.current || '';
      
      const userMsg: IMessage = {
        id: userMsgId,
        conversation_id: currentConvId,
        role: 'user',
        content: messageText,
        created_at: new Date().toISOString(),
      };

      const assistantMsgId = generateUUID();
      const assistantPlaceholder: IMessage = {
        id: assistantMsgId,
        conversation_id: currentConvId,
        role: 'assistant',
        content: '',
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMsg, assistantPlaceholder]);

      const reqPayload: IChatRequest = {
        message: messageText,
        conversation_id: activeConvRef.current,
        provider: options?.provider || 'gemini',
        file_ids: options?.fileIds || null,
        context: options?.context || null,
      };

      await aiApi.streamChat(
        reqPayload,
        (chunk: StreamChunkPayload) => {
          if (chunk.conversation_id && !activeConvRef.current) {
            setActiveConversationId(chunk.conversation_id);
            activeConvRef.current = chunk.conversation_id;
          }

          if (chunk.type === 'chunk' && chunk.content) {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantMsgId ? { ...msg, content: msg.content + chunk.content } : msg
              )
            );
          } else if (chunk.type === 'complete') {
            if (chunk.message_id) {
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === assistantMsgId ? { ...msg, id: chunk.message_id! } : msg
                )
              );
            }
          } else if (chunk.type === 'error') {
            setError(chunk.error || 'Streaming error occurred');
          }
        },
        () => {
          setIsStreaming(false);
          abortControllerRef.current = null;
          queryClient.invalidateQueries({ queryKey: AI_QUERY_KEYS.conversations() });
          const targetId = activeConvRef.current;
          if (targetId) {
            queryClient.invalidateQueries({
              queryKey: AI_QUERY_KEYS.messages(targetId),
            });
            queryClient.invalidateQueries({
              queryKey: AI_QUERY_KEYS.conversation(targetId),
            });
          }
        },
        (err) => {
          setError(err.message || 'Error executing stream');
          setIsStreaming(false);
          abortControllerRef.current = null;
        },
        abortController.signal
      );
    },
    [isStreaming, stopStreaming, queryClient]
  );

  return {
    conversationId: activeConversationId,
    setConversationId: setActiveConversationId,
    messages,
    setMessages,
    isStreaming,
    error,
    sendMessage,
    stopStreaming,
  };
}