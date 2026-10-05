import { useCallback, useEffect, useMemo, useRef, useState, } from 'react';
import { useInfiniteQuery, useMutation, useQuery, useQueryClient, type QueryClient, } from '@tanstack/react-query';
import { generateUUID } from '@/lib/utils';
import { useOrganizationStore } from '@/stores';
import { invalidateAgentActionQueries } from './agent-actions';
import { aiApi, type ApprovalQueryParams, type ConversationQueryParams, type FileQueryParams, } from './api';
import { AI_QUERY_KEYS } from './constants';
import type { AgentActionRequest, AgentActionResponse } from './agent-actions';
import type { AIProvider, IAIConfigCreateRequest, IAIConfigUpdateRequest, IChatRequest, IConversation, IConversationCreateRequest, IConversationUpdateRequest, IKnowledgeBaseCreateRequest, IMessage, IQueryRequest, IToolConfirmationRequest, StreamChunkPayload, } from './types';
// Constants
const DEFAULT_CONVERSATION_PAGE_SIZE = 20;
// Cache helpers
function invalidateConversationsTree(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: ['ai', 'conversations'],
    });
}
function invalidateConfigsTree(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: ['ai', 'configs'],
    });
}
function invalidateControlPolicy(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: AI_QUERY_KEYS.controlPolicy(),
    });
}
function invalidateFilesTree(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: ['ai', 'files'],
    });
}
function invalidateKnowledgeBasesTree(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: ['ai', 'knowledge-bases'],
    });
}
function invalidateApprovalsTree(queryClient: QueryClient) {
    return queryClient.invalidateQueries({
        queryKey: ['ai', 'approvals'],
    });
}
function cacheConversation(queryClient: QueryClient, conversation: IConversation) {
    queryClient.setQueryData(AI_QUERY_KEYS.conversation(conversation.id), {
        success: true,
        data: conversation,
    });
}
// Query parameter contracts
export type InfiniteConversationQueryParams = Omit<ConversationQueryParams, 'page'>;
// Queries
export function useActiveConversations(params?: {
    page?: number;
    page_size?: number;
}) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.activeConversations(params),
        queryFn: () => aiApi.getActiveConversations(params),
    });
}
export function useConversations(params?: ConversationQueryParams) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.conversations(params),
        queryFn: () => aiApi.getConversations(params),
    });
}
export function useInfiniteConversations(params?: InfiniteConversationQueryParams) {
    const pageSize = params?.page_size ??
        DEFAULT_CONVERSATION_PAGE_SIZE;
    const queryParams = useMemo<InfiniteConversationQueryParams>(() => ({
        ...params,
        page_size: pageSize,
    }), [params, pageSize]);
    const query = useInfiniteQuery({
        queryKey: [
            'ai',
            'conversations',
            'infinite',
            queryParams,
        ] as const,
        initialPageParam: 1,
        queryFn: ({ pageParam }) => aiApi.getConversations({
            ...queryParams,
            page: pageParam,
        }),
        getNextPageParam: (lastPage) => {
            const pagination = lastPage.data;
            if (!pagination) {
                return undefined;
            }
            const currentPage = pagination.page;
            const totalPages = pagination.pages;
            if (typeof currentPage !==
                'number' ||
                typeof totalPages !==
                    'number' ||
                currentPage >= totalPages) {
                return undefined;
            }
            return currentPage + 1;
        },
        getPreviousPageParam: (firstPage) => {
            const pagination = firstPage.data;
            if (!pagination) {
                return undefined;
            }
            const currentPage = pagination.page;
            if (typeof currentPage !==
                'number' ||
                currentPage <= 1) {
                return undefined;
            }
            return currentPage - 1;
        },
    });
    const conversations = useMemo<IConversation[]>(() => {
        const seen = new Set<string>();
        const flattened: IConversation[] = [];
        for (const page of query.data?.pages ?? []) {
            for (const conversation of page.data?.items ?? []) {
                if (!conversation?.id ||
                    seen.has(conversation.id)) {
                    continue;
                }
                seen.add(conversation.id);
                flattened.push(conversation);
            }
        }
        return flattened;
    }, [query.data]);
    const total = query.data?.pages?.[0]
        ?.data?.total ??
        conversations.length;
    return {
        ...query,
        conversations,
        total,
    };
}
export function useConversation(id: string, options?: {
    enabled?: boolean;
}) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.conversation(id),
        queryFn: () => aiApi.getConversation(id),
        enabled: Boolean(id) &&
            (options?.enabled ?? true),
    });
}
export function useMessages(conversationId: string, params?: {
    page?: number;
    page_size?: number;
    role?: string;
}, options?: {
    enabled?: boolean;
}) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.messages(conversationId, params),
        queryFn: () => aiApi.getMessages(conversationId, params),
        enabled: Boolean(conversationId) &&
            (options?.enabled ?? true),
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
export function useAIConfigs(params?: {
    page?: number;
    page_size?: number;
}) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.configs(params),
        queryFn: () => aiApi.getConfigs(params),
    });
}
export function useAIControlPolicy() {
    return useQuery({
        queryKey: AI_QUERY_KEYS.controlPolicy(),
        queryFn: () => aiApi.getControlPolicy(),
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
export function useAIUsageSummary(params?: {
    start_date?: string;
    end_date?: string;
}) {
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
export function useAIApprovals(params?: ApprovalQueryParams) {
    return useQuery({
        queryKey: AI_QUERY_KEYS.approvals(params),
        queryFn: () => aiApi.getApprovals(params),
    });
}
export function useAIHealth() {
    return useQuery({
        queryKey: AI_QUERY_KEYS.health(),
        queryFn: () => aiApi.checkHealth(),
    });
}
// Conversation mutations
export function useCreateConversation() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IConversationCreateRequest) => aiApi.createConversation(payload),
        onSuccess: (response) => {
            if (response.data) {
                cacheConversation(queryClient, response.data);
            }
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useUpdateConversation() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ id, payload, }: {
            id: string;
            payload: IConversationUpdateRequest;
        }) => aiApi.updateConversation(id, payload),
        onSuccess: (response) => {
            if (response.data) {
                cacheConversation(queryClient, response.data);
            }
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useArchiveConversation() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => aiApi.archiveConversation(id),
        onSuccess: (response) => {
            if (response.data) {
                cacheConversation(queryClient, response.data);
            }
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useRestoreConversation() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => aiApi.restoreConversation(id),
        onSuccess: (response) => {
            if (response.data) {
                cacheConversation(queryClient, response.data);
            }
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useDeleteConversation() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ id, hardDelete, }: {
            id: string;
            hardDelete?: boolean;
        }) => aiApi.deleteConversation(id, hardDelete),
        onSuccess: (_response, variables) => {
            queryClient.removeQueries({
                queryKey: AI_QUERY_KEYS.conversation(variables.id),
                exact: true,
            });
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useSendChat() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IChatRequest) => aiApi.sendChat(payload),
        onSuccess: (response) => {
            const conversation = response.data
                ?.conversation;
            if (conversation) {
                cacheConversation(queryClient, conversation);
            }
            void invalidateConversationsTree(queryClient);
        },
    });
}
export function useAgentAction() {
    const queryClient = useQueryClient();
    const organizationId = useOrganizationStore((state) => state.currentOrganization?.id ?? null);
    return useMutation<AgentActionResponse, Error, AgentActionRequest>({
        mutationFn: (payload) => aiApi.executeAgentAction(payload),
        onSuccess: async (response, variables) => {
            const conversation = response.chatResponse.conversation;
            if (conversation) {
                cacheConversation(queryClient, conversation);
            }
            void invalidateConversationsTree(queryClient);
            await invalidateAgentActionQueries(queryClient, variables.context, response.result, organizationId);
        },
    });
}
// File mutations
export function useUploadFile() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ file, scope = 'organization', knowledgeBaseId, }: {
            file: File;
            scope?: 'organization' | 'user';
            knowledgeBaseId?: string;
        }) => aiApi.uploadFile(file, scope, knowledgeBaseId),
        onSuccess: () => {
            void invalidateFilesTree(queryClient);
        },
    });
}
export function useUploadChatAttachment() {
    return useMutation({
        mutationFn: (file: File) => aiApi.uploadChatAttachment(file),
    });
}
export function useDeleteFile() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => aiApi.deleteFile(id),
        onSuccess: () => {
            void invalidateFilesTree(queryClient);
        },
    });
}
// Knowledge-base mutations
export function useCreateKnowledgeBase() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IKnowledgeBaseCreateRequest) => aiApi.createKnowledgeBase(payload),
        onSuccess: () => {
            void invalidateKnowledgeBasesTree(queryClient);
        },
    });
}
// Business query mutations
export function useQueryBusiness() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IQueryRequest) => aiApi.queryBusiness(payload),
        onSuccess: (response) => {
            if (response.data
                ?.conversation_id) {
                void invalidateConversationsTree(queryClient);
            }
        },
    });
}
// AI configuration mutations
export function useCreateAIConfig() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IAIConfigCreateRequest) => aiApi.createConfig(payload),
        onSuccess: () => {
            void invalidateConfigsTree(queryClient);
        },
    });
}
export function useUpdateAIConfig() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ id, payload, }: {
            id: string;
            payload: IAIConfigUpdateRequest;
        }) => aiApi.updateConfig(id, payload),
        onSuccess: () => {
            void invalidateConfigsTree(queryClient);
        },
    });
}
export function useDeleteAIConfig() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => aiApi.deleteConfig(id),
        onSuccess: () => {
            void invalidateConfigsTree(queryClient);
        },
    });
}
export function useUpdateAIControlPolicy() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: aiApi.updateControlPolicy,
        onSuccess: () => {
            void invalidateControlPolicy(queryClient);
        },
    });
}
// Tool execution
export function useConfirmTool() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (payload: IToolConfirmationRequest) => aiApi.confirmTool(payload),
        onSuccess: () => {
            void invalidateConversationsTree(queryClient);
            void invalidateApprovalsTree(queryClient);
        },
    });
}
export function useDecideAIApproval() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: ({ id, approve, reason, }: {
            id: string;
            approve: boolean;
            reason?: string | null;
        }) => aiApi.decideApproval(id, {
            approve,
            reason,
        }),
        onSuccess: () => {
            void invalidateApprovalsTree(queryClient);
            void invalidateConversationsTree(queryClient);
        },
    });
}
// Real-time AI chat streaming
interface SendMessageOptions {
    provider?: AIProvider;
    fileIds?: string[];
    context?: Record<string, unknown>;
    useRag?: boolean;
}
export function useAIChatStream(initialConversationId?: string) {
    const queryClient = useQueryClient();
    const [activeConversationId, setActiveConversationId,] = useState<string | undefined>(initialConversationId);
    const [messages, setMessages,] = useState<IMessage[]>([]);
    const [isStreaming, setIsStreaming,] = useState(false);
    const [error, setError,] = useState<string | null>(null);
    const activeConversationRef = useRef<string | undefined>(initialConversationId);
    const abortControllerRef = useRef<AbortController | null>(null);
    const establishedConversationRef = useRef<string | null>(null);
    const setConversationId = useCallback((conversationId?: string) => {
        activeConversationRef.current =
            conversationId;
        setActiveConversationId(conversationId);
    }, []);
    useEffect(() => {
        if (initialConversationId ===
            activeConversationRef.current) {
            return;
        }
        setConversationId(initialConversationId);
    }, [
        initialConversationId,
        setConversationId,
    ]);
    const stopStreaming = useCallback(() => {
        abortControllerRef.current
            ?.abort();
        abortControllerRef.current =
            null;
        setIsStreaming(false);
    }, []);
    const bindMessagesToConversation = useCallback((conversationId: string) => {
        setMessages((currentMessages) => currentMessages.map((message) => message.conversation_id
            ? message
            : {
                ...message,
                conversation_id: conversationId,
            }));
    }, []);
    const handleConversationEstablished = useCallback((conversationId: string) => {
        const conversationChanged = activeConversationRef.current !==
            conversationId;
        if (conversationChanged) {
            setConversationId(conversationId);
            bindMessagesToConversation(conversationId);
        }
        if (establishedConversationRef.current ===
            conversationId) {
            return;
        }
        establishedConversationRef.current =
            conversationId;
        void invalidateConversationsTree(queryClient);
    }, [
        bindMessagesToConversation,
        queryClient,
        setConversationId,
    ]);
    const sendMessage = useCallback(async (messageText: string, options?: SendMessageOptions) => {
        const normalizedMessage = messageText.trim();
        if (!normalizedMessage) {
            setError('Message cannot be empty.');
            return;
        }
        if (isStreaming) {
            stopStreaming();
        }
        setError(null);
        setIsStreaming(true);
        establishedConversationRef.current =
            null;
        const abortController = new AbortController();
        abortControllerRef.current =
            abortController;
        const currentConversationId = activeConversationRef.current ??
            '';
        const userMessageId = generateUUID();
        const assistantMessageId = generateUUID();
        const now = new Date().toISOString();
        const userMessage: IMessage = {
            id: userMessageId,
            conversation_id: currentConversationId,
            role: 'user',
            content: normalizedMessage,
            created_at: now,
        };
        const assistantPlaceholder: IMessage = {
            id: assistantMessageId,
            conversation_id: currentConversationId,
            role: 'assistant',
            content: '',
            created_at: now,
        };
        setMessages((currentMessages) => [
            ...currentMessages,
            userMessage,
            assistantPlaceholder,
        ]);
        const requestPayload: IChatRequest = {
            message: normalizedMessage,
            conversation_id: activeConversationRef.current ??
                null,
            provider: options?.provider ??
                'gemini',
            file_ids: options?.fileIds ??
                null,
            context: options?.context ??
                null,
            use_rag: options?.useRag ??
                true,
        };
        await aiApi.streamChat(requestPayload, (chunk: StreamChunkPayload) => {
            // ---------------------------------------------------------------
            // Conversation event
            // ---------------------------------------------------------------
            if (chunk.type ===
                'conversation') {
                const conversationId = chunk.conversation_id;
                if (conversationId) {
                    handleConversationEstablished(conversationId);
                }
                return;
            }
            if (chunk.conversation_id &&
                !activeConversationRef.current) {
                handleConversationEstablished(chunk.conversation_id);
            }
            // ---------------------------------------------------------------
            // Content event
            // ---------------------------------------------------------------
            if (chunk.type ===
                'chunk') {
                const content = chunk.content;
                if (!content) {
                    return;
                }
                setMessages((currentMessages) => currentMessages.map((message) => message.id ===
                    assistantMessageId
                    ? {
                        ...message,
                        content: message.content +
                            content,
                    }
                    : message));
                return;
            }
            // ---------------------------------------------------------------
            // Completion event
            // ---------------------------------------------------------------
            if (chunk.type ===
                'complete') {
                const conversationId = chunk.conversation_id;
                const serverMessageId = chunk.message_id;
                if (conversationId) {
                    handleConversationEstablished(conversationId);
                }
                if (serverMessageId) {
                    setMessages((currentMessages) => currentMessages.map((message) => message.id ===
                        assistantMessageId
                        ? {
                            ...message,
                            id: serverMessageId,
                            conversation_id: conversationId ??
                                message.conversation_id,
                        }
                        : message));
                }
                return;
            }
            // ---------------------------------------------------------------
            // Stream error
            // ---------------------------------------------------------------
            if (chunk.type ===
                'error') {
                setError(chunk.error ??
                    'Streaming error occurred.');
            }
        }, 
        // -----------------------------------------------------------------
        // Stream completed
        // -----------------------------------------------------------------
        () => {
            setIsStreaming(false);
            abortControllerRef.current =
                null;
            void invalidateConversationsTree(queryClient);
        }, 
        // -----------------------------------------------------------------
        // Stream failed
        // -----------------------------------------------------------------
        (streamError) => {
            setError(streamError.message ||
                'Unable to complete the AI response.');
            setIsStreaming(false);
            abortControllerRef.current =
                null;
            void invalidateConversationsTree(queryClient);
        }, abortController.signal);
    }, [
        handleConversationEstablished,
        isStreaming,
        queryClient,
        stopStreaming,
    ]);
    useEffect(() => {
        return () => {
            abortControllerRef.current
                ?.abort();
            abortControllerRef.current =
                null;
        };
    }, []);
    return {
        conversationId: activeConversationId,
        setConversationId,
        messages,
        setMessages,
        isStreaming,
        error,
        sendMessage,
        stopStreaming,
    };
}
