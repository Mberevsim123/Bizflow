import { apiClient, getAuthToken } from '@/lib/api-client';
import { useOrganizationStore } from '@/stores';
import { APIResponse, PaginatedResponse } from '@/types/api.types';
import type {
  IAIConfigCreateRequest,
  IAIConfigResponse,
  IAIConfigUpdateRequest,
  IAIFileResponse,
  IAIUsageResponse,
  IAIUsageSummaryResponse,
  IChatRequest,
  IChatResponse,
  IConversation,
  IConversationCreateRequest,
  IConversationUpdateRequest,
  IKnowledgeBaseCreateRequest,
  IKnowledgeBaseResponse,
  IMessage,
  IQueryRequest,
  IQueryResponse,
  IToolConfirmationRequest,
  IToolSpecResponse,
  StreamChunkPayload,
} from './types';

// ==========================================
// Types & Helper Definitions
// ==========================================

export interface ConversationQueryParams {
  page?: number;
  page_size?: number;
  include_archived?: boolean;
  include_deleted?: boolean;
  search?: string;
  sort_by?: string;
  sort_desc?: boolean;
}

export interface FileQueryParams {
  page?: number;
  page_size?: number;
  scope?: 'organization' | 'user' | 'conversation';
  status?: 'uploaded' | 'processing' | 'completed' | 'failed';
}

export interface UsageQueryParams {
  page?: number;
  page_size?: number;
  user_filter?: string;
  provider?: string;
  start_date?: string;
  end_date?: string;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}

/**
 * Handles Server-Sent Events (SSE) stream parsing for AI Chat.
 */
async function processSSEStream(
  response: Response,
  onChunk: (chunk: StreamChunkPayload) => void,
  onComplete: () => void
): Promise<void> {
  const reader = response.body?.getReader();
  if (!reader) throw new Error('Response body is missing or non-readable');

  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed.startsWith('data: ')) continue;

      const rawData = trimmed.replace('data: ', '').trim();
      if (rawData === '[DONE]') {
        onComplete();
        return;
      }

      try {
        const parsed: StreamChunkPayload = JSON.parse(rawData);
        onChunk(parsed);
      } catch (err) {
        console.error('Failed to parse SSE payload:', err, rawData);
      }
    }
  }

  onComplete();
}

// ==========================================
// AI API Service Module
// ==========================================

export const aiApi = {
  // ----------------------------------------
  // Conversations
  // ----------------------------------------

  createConversation: async (
    payload: IConversationCreateRequest
  ): Promise<APIResponse<IConversation>> => {
    return apiClient.post('/ai/conversations', payload);
  },

  getActiveConversations: async (
    params?: PaginationParams
  ): Promise<APIResponse<PaginatedResponse<IConversation>>> => {
    return apiClient.get('/ai/conversations/active', { params });
  },

  getConversations: async (
    params?: ConversationQueryParams
  ): Promise<APIResponse<PaginatedResponse<IConversation>>> => {
    return apiClient.get('/ai/conversations', { params });
  },

  getConversation: async (
    id: string
  ): Promise<APIResponse<IConversation>> => {
    return apiClient.get(`/ai/conversations/${id}`);
  },

  updateConversation: async (
    id: string,
    payload: IConversationUpdateRequest
  ): Promise<APIResponse<IConversation>> => {
    return apiClient.patch(`/ai/conversations/${id}`, payload);
  },

  archiveConversation: async (id: string): Promise<APIResponse<IConversation>> => {
    return apiClient.post(`/ai/conversations/${id}/archive`);
  },

  restoreConversation: async (id: string): Promise<APIResponse<IConversation>> => {
    return apiClient.post(`/ai/conversations/${id}/restore`);
  },

  deleteConversation: async (id: string, hardDelete = false): Promise<void> => {
    return apiClient.delete(`/ai/conversations/${id}`, { params: { hard_delete: hardDelete } });
  },

  // ----------------------------------------
  // Messages
  // ----------------------------------------

  getMessages: async (
    conversationId: string,
    params?: PaginationParams & { role?: string }
  ): Promise<APIResponse<PaginatedResponse<IMessage>>> => {
    return apiClient.get(`/ai/conversations/${conversationId}/messages`, { params });
  },

  // ----------------------------------------
  // Chat & Streaming
  // ----------------------------------------

  sendChat: async (payload: IChatRequest): Promise<APIResponse<IChatResponse>> => {
    return apiClient.post('/ai/chat', { ...payload, stream: false });
  },

  streamChat: async (
    payload: IChatRequest,
    onChunk: (chunk: StreamChunkPayload) => void,
    onComplete: () => void,
    onError: (err: Error) => void,
    signal?: AbortSignal
  ): Promise<void> => {
    if (!payload.message?.trim()) {
      onError(new Error('Message content cannot be empty'));
      return;
    }

    const baseUrl =
      apiClient.defaults.baseURL ||
      process.env.NEXT_PUBLIC_API_URL ||
      'http://localhost:8000/api/v1';

    const token = getAuthToken();
    const orgId = useOrganizationStore.getState().currentOrganization?.id || null;

    try {
      const response = await fetch(`${baseUrl}/ai/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...(orgId ? { 'X-Organization-ID': orgId } : {}),
        },
        body: JSON.stringify({
          message: payload.message.trim(),
          conversation_id: payload.conversation_id || null,
          title: payload.title || null,
          provider: payload.provider || null,
          model: payload.model || null,
          context: payload.context || null,
          file_ids: payload.file_ids || null,
          stream: true,
        }),
        signal,
      });

      if (response.status === 422) {
        const errData = await response.json();
        console.error('FastAPI 422 Validation Error Payload:', errData);
        const detail = errData.detail || errData.message;
        const detailMsg = Array.isArray(detail)
          ? detail.map((e) => `${e.loc?.join('.') || 'body'}: ${e.msg}`).join(', ')
          : typeof detail === 'string'
          ? detail
          : JSON.stringify(detail);

        throw new Error(`Validation Error (422): ${detailMsg}`);
      }

      if (!response.ok) {
        throw new Error(`Streaming failed with status: ${response.status}`);
      }

      await processSSEStream(response, onChunk, onComplete);
    } catch (err: unknown) {
      if (err instanceof Error && err.name === 'AbortError') return;
      onError(err instanceof Error ? err : new Error(String(err)));
    }
  },

  // ----------------------------------------
  // Document Intelligence & Files
  // ----------------------------------------

  uploadFile: async (
    file: File,
    scope: 'organization' | 'user' | 'conversation' = 'organization',
    knowledgeBaseId?: string
  ): Promise<APIResponse<IAIFileResponse>> => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('scope', scope);
    if (knowledgeBaseId) {
      formData.append('knowledge_base_id', knowledgeBaseId);
    }

    return apiClient.post('/ai/files/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  getFiles: async (
    params?: FileQueryParams
  ): Promise<APIResponse<PaginatedResponse<IAIFileResponse>>> => {
    return apiClient.get('/ai/files', { params });
  },

  deleteFile: async (id: string): Promise<void> => {
    return apiClient.delete(`/ai/files/${id}`);
  },

  // ----------------------------------------
  // Knowledge Bases
  // ----------------------------------------

  createKnowledgeBase: async (
    payload: IKnowledgeBaseCreateRequest
  ): Promise<APIResponse<IKnowledgeBaseResponse>> => {
    return apiClient.post('/ai/knowledge-bases', payload);
  },

  getKnowledgeBases: async (): Promise<APIResponse<IKnowledgeBaseResponse[]>> => {
    return apiClient.get('/ai/knowledge-bases');
  },

  // ----------------------------------------
  // Business RAG Queries
  // ----------------------------------------

  queryBusiness: async (payload: IQueryRequest): Promise<APIResponse<IQueryResponse>> => {
    return apiClient.post('/ai/query', { use_rag: true, ...payload });
  },

  // ----------------------------------------
  // Configuration Management
  // ----------------------------------------

  createConfig: async (payload: IAIConfigCreateRequest): Promise<APIResponse<IAIConfigResponse>> => {
    return apiClient.post('/ai/configs', payload);
  },

  getConfigs: async (
    params?: PaginationParams
  ): Promise<APIResponse<PaginatedResponse<IAIConfigResponse>>> => {
    return apiClient.get('/ai/configs', { params });
  },

  updateConfig: async (
    id: string,
    payload: IAIConfigUpdateRequest
  ): Promise<APIResponse<IAIConfigResponse>> => {
    return apiClient.patch(`/ai/configs/${id}`, payload);
  },

  deleteConfig: async (id: string): Promise<void> => {
    return apiClient.delete(`/ai/configs/${id}`);
  },

  // ----------------------------------------
  // Usage & Metrics
  // ----------------------------------------

  getUsage: async (
    params?: UsageQueryParams
  ): Promise<APIResponse<PaginatedResponse<IAIUsageResponse>>> => {
    return apiClient.get('/ai/usage', { params });
  },

  getUsageSummary: async (params?: {
    start_date?: string;
    end_date?: string;
  }): Promise<APIResponse<IAIUsageSummaryResponse>> => {
    return apiClient.get('/ai/usage/summary', { params });
  },

  // ----------------------------------------
  // Tools Execution
  // ----------------------------------------

  listTools: async (): Promise<APIResponse<IToolSpecResponse[]>> => {
    return apiClient.get('/ai/tools');
  },

  confirmTool: async (
    payload: IToolConfirmationRequest
  ): Promise<APIResponse<Record<string, unknown>>> => {
    return apiClient.post('/ai/tools/confirm', { confirm: true, ...payload });
  },

  // ----------------------------------------
  // System Health
  // ----------------------------------------

  checkHealth: async (): Promise<APIResponse<{ status: string; provider?: string; error?: string }>> => {
    return apiClient.get('/ai/health');
  },
};