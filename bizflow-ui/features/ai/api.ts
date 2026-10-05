
import type { AxiosResponse } from "axios";

import { apiClient, getAuthToken } from "@/lib/api-client";
import type { APIResponse, PaginatedResponse } from "@/lib/api-types";
import { useOrganizationStore } from "@/stores";

import {
  buildAgentActionChatContext,
  buildAgentActionMessage,
  extractAgentActionResult,
  type AgentActionRequest,
  type AgentActionResponse,
} from "./agent-actions";
import type {
  IAIConfigCreateRequest,
  IAIConfigResponse,
  IAIConfigUpdateRequest,
  IAIControlPolicyResponse,
  IAIControlPolicyUpdateRequest,
  IAIApprovalDecisionRequest,
  IAIApprovalResponse,
  AIApprovalStatus,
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
} from "./types";

// =============================================================================
// Query parameter contracts
// =============================================================================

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
  scope?: "organization" | "user";
  status?: "uploaded" | "processing" | "completed" | "failed";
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

export interface ApprovalQueryParams extends PaginationParams {
  status?: AIApprovalStatus;
}

// =============================================================================
// REST response normalization
// =============================================================================

/**
 * Converts the transport-level Axios response into BizFlow's application-level
 * API response.
 *
 * The shared `apiClient` intentionally returns `AxiosResponse<T>`. Feature API
 * modules should not leak that transport wrapper into hooks or UI components.
 *
 * Contract:
 *
 * AxiosResponse<APIResponse<T>>
 *              ↓
 *        APIResponse<T>
 */
async function unwrapAPIResponse<T>(
  request: Promise<AxiosResponse<APIResponse<T>>>
): Promise<APIResponse<T>> {
  const response = await request;
  return response.data;
}

// =============================================================================
// Server-Sent Events
// =============================================================================

/**
 * Parse the SSE stream returned by the AI chat endpoint.
 *
 * Streaming intentionally uses the Fetch API instead of Axios because direct
 * access to `ReadableStream` is required for token-by-token processing.
 */
async function processSSEStream(
  response: Response,
  onChunk: (chunk: StreamChunkPayload) => void,
  onComplete: () => void
): Promise<void> {
  const reader = response.body?.getReader();

  if (!reader) {
    throw new Error("Response body is missing or non-readable.");
  }

  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(value, {
        stream: true,
      });

      const events = buffer.split("\n\n");
      buffer = events.pop() ?? "";

      for (const event of events) {
        const dataLines = event
          .split("\n")
          .map((line) => line.trim())
          .filter((line) => line.startsWith("data:"));

        if (dataLines.length === 0) {
          continue;
        }

        const rawData = dataLines
          .map((line) => line.slice(5).trimStart())
          .join("\n")
          .trim();

        if (!rawData) {
          continue;
        }

        if (rawData === "[DONE]") {
          onComplete();
          return;
        }

        try {
          const parsed =
            JSON.parse(rawData) as StreamChunkPayload;

          onChunk(parsed);
        } catch (error) {
          console.error(
            "Failed to parse AI SSE payload:",
            error,
            rawData
          );
        }
      }
    }

    // Flush any final decoder bytes.
    buffer += decoder.decode();

    if (buffer.trim()) {
      const dataLines = buffer
        .split("\n")
        .map((line) => line.trim())
        .filter((line) => line.startsWith("data:"));

      if (dataLines.length > 0) {
        const rawData = dataLines
          .map((line) => line.slice(5).trimStart())
          .join("\n")
          .trim();

        if (rawData && rawData !== "[DONE]") {
          try {
            const parsed =
              JSON.parse(rawData) as StreamChunkPayload;

            onChunk(parsed);
          } catch (error) {
            console.error(
              "Failed to parse final AI SSE payload:",
              error,
              rawData
            );
          }
        }
      }
    }

    onComplete();
  } finally {
    reader.releaseLock();
  }
}

// =============================================================================
// AI API service
// =============================================================================

export const aiApi = {
  // ===========================================================================
  // Conversations
  // ===========================================================================

  createConversation: async (
    payload: IConversationCreateRequest
  ): Promise<APIResponse<IConversation>> => {
    return unwrapAPIResponse(
      apiClient.post<APIResponse<IConversation>>(
        "/ai/conversations",
        payload
      )
    );
  },

  getActiveConversations: async (
    params?: PaginationParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IConversation>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IConversation>
        >
      >(
        "/ai/conversations/active",
        { params }
      )
    );
  },

  getConversations: async (
    params?: ConversationQueryParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IConversation>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IConversation>
        >
      >(
        "/ai/conversations",
        { params }
      )
    );
  },

  getConversation: async (
    id: string
  ): Promise<APIResponse<IConversation>> => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<IConversation>
      >(
        `/ai/conversations/${id}`
      )
    );
  },

  updateConversation: async (
    id: string,
    payload: IConversationUpdateRequest
  ): Promise<APIResponse<IConversation>> => {
    return unwrapAPIResponse(
      apiClient.patch<
        APIResponse<IConversation>
      >(
        `/ai/conversations/${id}`,
        payload
      )
    );
  },

  archiveConversation: async (
    id: string
  ): Promise<APIResponse<IConversation>> => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IConversation>
      >(
        `/ai/conversations/${id}/archive`
      )
    );
  },

  restoreConversation: async (
    id: string
  ): Promise<APIResponse<IConversation>> => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IConversation>
      >(
        `/ai/conversations/${id}/restore`
      )
    );
  },

  deleteConversation: async (
    id: string,
    hardDelete = false
  ): Promise<void> => {
    await apiClient.delete(
      `/ai/conversations/${id}`,
      {
        params: {
          hard_delete: hardDelete,
        },
      }
    );
  },

  // ===========================================================================
  // Messages
  // ===========================================================================

  getMessages: async (
    conversationId: string,
    params?: PaginationParams & {
      role?: string;
    }
  ): Promise<
    APIResponse<
      PaginatedResponse<IMessage>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IMessage>
        >
      >(
        `/ai/conversations/${conversationId}/messages`,
        { params }
      )
    );
  },

  // ===========================================================================
  // Chat
  // ===========================================================================

  sendChat: async (
    payload: IChatRequest
  ): Promise<APIResponse<IChatResponse>> => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IChatResponse>
      >(
        "/ai/chat",
        {
          ...payload,
          stream: false,
        }
      )
    );
  },

  executeAgentAction: async (
    payload: AgentActionRequest
  ): Promise<AgentActionResponse> => {
    const response = await aiApi.sendChat({
      message: buildAgentActionMessage(payload),
      conversation_id: payload.conversationId ?? null,
      context: buildAgentActionChatContext(payload),
      use_rag: payload.useRag ?? true,
      stream: false,
    });

    if (!response.data) {
      throw new Error("The AI action did not return a response.");
    }

    return {
      result: extractAgentActionResult(response.data),
      chatResponse: response.data,
    };
  },

  // ===========================================================================
  // Streaming chat
  // ===========================================================================

  streamChat: async (
    payload: IChatRequest,
    onChunk: (
      chunk: StreamChunkPayload
    ) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
    signal?: AbortSignal
  ): Promise<void> => {
    const normalizedMessage =
      payload.message?.trim();

    if (!normalizedMessage) {
      onError(
        new Error(
          "Message content cannot be empty."
        )
      );

      return;
    }

    const baseUrl =
      apiClient.defaults.baseURL ??
      process.env.NEXT_PUBLIC_API_URL ??
      "http://localhost:8000/api/v1";

    const token =
      getAuthToken();

    const organizationId =
      useOrganizationStore
        .getState()
        .currentOrganization
        ?.id ?? null;

    try {
      const response =
        await fetch(
          `${baseUrl}/ai/chat`,
          {
            method: "POST",

            headers: {
              "Content-Type":
                "application/json",
              Accept:
                "text/event-stream",

              ...(token
                ? {
                    Authorization:
                      `Bearer ${token}`,
                  }
                : {}),

              ...(organizationId
                ? {
                    "X-Organization-ID":
                      organizationId,
                  }
                : {}),
            },

            body: JSON.stringify({
              message:
                normalizedMessage,

              conversation_id:
                payload.conversation_id ??
                null,

              title:
                payload.title ??
                null,

              provider:
                payload.provider ??
                null,

              model:
                payload.model ??
                null,

              context:
                payload.context ??
                null,

              file_ids:
                payload.file_ids ??
                null,

              use_rag:
                payload.use_rag ??
                true,

              stream: true,
            }),

            signal,
            credentials: "include",
          }
        );

      if (
        response.status ===
        422
      ) {
        const errorData:
          unknown =
          await response.json();

        console.error(
          "FastAPI 422 validation error:",
          errorData
        );

        let detailMessage =
          "The chat request could not be validated.";

        if (
          errorData &&
          typeof errorData ===
            "object"
        ) {
          const payload =
            errorData as Record<
              string,
              unknown
            >;

          const detail =
            payload.detail ??
            payload.message;

          if (
            Array.isArray(
              detail
            )
          ) {
            detailMessage =
              detail
                .map(
                  (
                    item:
                      unknown
                  ) => {
                    if (
                      !item ||
                      typeof item !==
                        "object"
                    ) {
                      return String(
                        item
                      );
                    }

                    const error =
                      item as Record<
                        string,
                        unknown
                      >;

                    const location =
                      Array.isArray(
                        error.loc
                      )
                        ? error.loc.join(
                            "."
                          )
                        : "body";

                    const message =
                      typeof error.msg ===
                      "string"
                        ? error.msg
                        : "Invalid value";

                    return `${location}: ${message}`;
                  }
                )
                .join(", ");
          } else if (
            typeof detail ===
            "string"
          ) {
            detailMessage =
              detail;
          } else if (
            detail !==
            undefined
          ) {
            try {
              detailMessage =
                JSON.stringify(
                  detail
                );
            } catch {
              detailMessage =
                "The chat request could not be validated.";
            }
          }
        }

        throw new Error(
          `Validation Error (422): ${detailMessage}`
        );
      }

      if (!response.ok) {
        let serverMessage:
          string | null = null;

        try {
          const errorData:
            unknown =
            await response.json();

          if (
            errorData &&
            typeof errorData ===
              "object"
          ) {
            const payload =
              errorData as Record<
                string,
                unknown
              >;

            const candidate =
              payload.detail ??
              payload.message ??
              payload.error;

            if (
              typeof candidate ===
              "string"
            ) {
              serverMessage =
                candidate;
            }
          }
        } catch {
          // Response may not contain JSON.
        }

        throw new Error(
          serverMessage ??
            `Streaming failed with status ${response.status}.`
        );
      }

      await processSSEStream(
        response,
        onChunk,
        onComplete
      );
    } catch (
      error: unknown
    ) {
      if (
        error instanceof Error &&
        error.name ===
          "AbortError"
      ) {
        return;
      }

      onError(
        error instanceof Error
          ? error
          : new Error(
              String(error)
            )
      );
    }
  },

  // ===========================================================================
  // Document intelligence & files
  // ===========================================================================

  uploadFile: async (
    file: File,
    scope: "organization" | "user" = "organization",
    knowledgeBaseId?: string
  ): Promise<APIResponse<IAIFileResponse>> => {
    const formData = new FormData();

    formData.append("file", file);
    formData.append("scope", scope);

    if (knowledgeBaseId) {
      formData.append(
        "knowledge_base_id",
        knowledgeBaseId
      );
    }

    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IAIFileResponse>
      >(
        "/ai/files/upload",
        formData
      )
    );
  },

  uploadChatAttachment: async (
    file: File
  ): Promise<APIResponse<IAIFileResponse>> => {
    const formData = new FormData();

    formData.append("file", file);

    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IAIFileResponse>
      >(
        "/ai/chat/attachments",
        formData
      )
    );
  },

  getFiles: async (
    params?: FileQueryParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IAIFileResponse>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IAIFileResponse>
        >
      >(
        "/ai/files",
        { params }
      )
    );
  },

  deleteFile: async (
    id: string
  ): Promise<void> => {
    await apiClient.delete(
      `/ai/files/${id}`
    );
  },

  // ===========================================================================
  // Knowledge bases
  // ===========================================================================

  createKnowledgeBase: async (
    payload: IKnowledgeBaseCreateRequest
  ): Promise<
    APIResponse<IKnowledgeBaseResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IKnowledgeBaseResponse>
      >(
        "/ai/knowledge-bases",
        payload
      )
    );
  },

  getKnowledgeBases:
    async (): Promise<
      APIResponse<
        IKnowledgeBaseResponse[]
      >
    > => {
      return unwrapAPIResponse(
        apiClient.get<
          APIResponse<
            IKnowledgeBaseResponse[]
          >
        >(
          "/ai/knowledge-bases"
        )
      );
    },

  // ===========================================================================
  // Business RAG queries
  // ===========================================================================

  queryBusiness: async (
    payload: IQueryRequest
  ): Promise<
    APIResponse<IQueryResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IQueryResponse>
      >(
        "/ai/query",
        {
          use_rag: true,
          ...payload,
        }
      )
    );
  },

  // ===========================================================================
  // Configuration management
  // ===========================================================================

  createConfig: async (
    payload: IAIConfigCreateRequest
  ): Promise<
    APIResponse<IAIConfigResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<IAIConfigResponse>
      >(
        "/ai/configs",
        payload
      )
    );
  },

  getConfigs: async (
    params?: PaginationParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IAIConfigResponse>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IAIConfigResponse>
        >
      >(
        "/ai/configs",
        { params }
      )
    );
  },

  updateConfig: async (
    id: string,
    payload: IAIConfigUpdateRequest
  ): Promise<
    APIResponse<IAIConfigResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.patch<
        APIResponse<IAIConfigResponse>
      >(
        `/ai/configs/${id}`,
        payload
      )
    );
  },

  deleteConfig: async (
    id: string
  ): Promise<void> => {
    await apiClient.delete(
      `/ai/configs/${id}`
    );
  },

  getControlPolicy:
    async (): Promise<
      APIResponse<IAIControlPolicyResponse>
    > => {
      return unwrapAPIResponse(
        apiClient.get<
          APIResponse<IAIControlPolicyResponse>
        >(
          "/ai/control-policy"
        )
      );
    },

  updateControlPolicy: async (
    payload: IAIControlPolicyUpdateRequest
  ): Promise<
    APIResponse<IAIControlPolicyResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.patch<
        APIResponse<IAIControlPolicyResponse>
      >(
        "/ai/control-policy",
        payload
      )
    );
  },

  // ===========================================================================
  // Usage & metrics
  // ===========================================================================

  getUsage: async (
    params?: UsageQueryParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IAIUsageResponse>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IAIUsageResponse>
        >
      >(
        "/ai/usage",
        { params }
      )
    );
  },

  getUsageSummary: async (
    params?: {
      start_date?: string;
      end_date?: string;
    }
  ): Promise<
    APIResponse<IAIUsageSummaryResponse>
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<IAIUsageSummaryResponse>
      >(
        "/ai/usage/summary",
        { params }
      )
    );
  },

  // ===========================================================================
  // Tool execution
  // ===========================================================================

  listTools:
    async (): Promise<
      APIResponse<
        IToolSpecResponse[]
      >
    > => {
      return unwrapAPIResponse(
        apiClient.get<
          APIResponse<
            IToolSpecResponse[]
          >
        >(
          "/ai/tools"
        )
      );
    },

  confirmTool: async (
    payload: IToolConfirmationRequest
  ): Promise<
    APIResponse<
      Record<string, unknown>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<
          Record<
            string,
            unknown
          >
        >
      >(
        "/ai/tools/confirm",
        {
          confirm: true,
          ...payload,
        }
      )
    );
  },

  getApprovals: async (
    params?: ApprovalQueryParams
  ): Promise<
    APIResponse<
      PaginatedResponse<IAIApprovalResponse>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<
          PaginatedResponse<IAIApprovalResponse>
        >
      >(
        "/ai/approvals",
        { params }
      )
    );
  },

  getApproval: async (
    id: string
  ): Promise<APIResponse<IAIApprovalResponse>> => {
    return unwrapAPIResponse(
      apiClient.get<
        APIResponse<IAIApprovalResponse>
      >(
        `/ai/approvals/${id}`
      )
    );
  },

  decideApproval: async (
    id: string,
    payload: IAIApprovalDecisionRequest
  ): Promise<
    APIResponse<
      Record<string, unknown>
    >
  > => {
    return unwrapAPIResponse(
      apiClient.post<
        APIResponse<
          Record<
            string,
            unknown
          >
        >
      >(
        `/ai/approvals/${id}/decision`,
        payload
      )
    );
  },

  // ===========================================================================
  // System health
  // ===========================================================================

  checkHealth:
    async (): Promise<
      APIResponse<{
        status: string;
        provider?: string;
        error?: string;
      }>
    > => {
      return unwrapAPIResponse(
        apiClient.get<
          APIResponse<{
            status: string;
            provider?: string;
            error?: string;
          }>
        >(
          "/ai/health"
        )
      );
    },
};
