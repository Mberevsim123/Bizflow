/**
 * TypeScript definitions for the BizFlow AI Module.
 * Strictly aligned with backend Pydantic schemas and database models.
 */

export type AIProvider = 'gemini' | 'openai' | 'anthropic';
export type MessageRole = 'system' | 'user' | 'assistant' | 'tool';
export type ConversationStatus = 'active' | 'archived' | 'deleted';
export type AIFileScope = 'organization' | 'user' | 'conversation';
export type FileProcessingStatus = 'uploaded' | 'processing' | 'completed' | 'failed';
export type ToolExecutionStatus =
  | 'pending'
  | 'confirmation_required'
  | 'executing'
  | 'completed'
  | 'failed'
  | 'cancelled';
export type ToolRiskLevel = 'low' | 'medium' | 'high' | 'critical';
export type ToolCategory =
  | 'crm'
  | 'sales'
  | 'inventory'
  | 'purchasing'
  | 'catalog'
  | 'analytics'
  | 'audit'
  | 'finance'
  | 'document'
  | 'read';

export interface IMessage {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  provider?: AIProvider | null;
  model?: string | null;
  token_usage?: {
    input_tokens?: number;
    output_tokens?: number;
    total_tokens?: number;
    [key: string]: any;
  } | null;
  tool_calls?: Array<{
    id?: string;
    tool_name?: string;
    name?: string;
    arguments?: Record<string, any>;
    args?: Record<string, any>;
    [key: string]: any;
  }> | null;
  is_summary?: boolean;
  metadata?: Record<string, any> | null;
  created_at: string;
}

export interface IConversation {
  id: string;
  organization_id: string;
  user_id: string;
  title: string;
  title_generated?: boolean;
  provider: AIProvider;
  model: string;
  status: ConversationStatus;
  context?: Record<string, any> | null;
  metadata?: Record<string, any> | null;
  message_count?: number;
  token_usage_total?: number;
  last_message_at?: string | null;
  created_at: string;
  updated_at: string;
  messages?: IMessage[];
}

export interface IConversationCreateRequest {
  title?: string;
  provider?: AIProvider | null;
  model?: string | null;
  context?: Record<string, any> | null;
  metadata?: Record<string, any> | null;
}

export interface IConversationUpdateRequest {
  title?: string;
  status?: ConversationStatus;
}

export interface IChatRequest {
  message: string;
  conversation_id?: string | null;
  title?: string | null;
  provider?: AIProvider | null;
  model?: string | null;
  context?: Record<string, any> | null;
  file_ids?: string[] | null;
  use_rag?: boolean;
  stream?: boolean;
}

export interface IAIToolCallResponse {
  id: string;
  organization_id: string;
  user_id: string;
  conversation_id: string;
  message_id?: string | null;
  tool_name: string;
  arguments: Record<string, any>;
  status: ToolExecutionStatus;
  result?: Record<string, any> | null;
  error?: string | null;
  duration_ms?: number | null;
  metadata?: Record<string, any> | null;
  created_at: string;
}

export interface IChatResponse {
  conversation_id: string;
  title: string;
  message: IMessage;
  usage?: IAIUsageResponse | null;
  tool_calls?: IAIToolCallResponse[] | null;
  rag_sources?: Array<{
    chunk_id: string;
    file_id: string;
    score: number;
    [key: string]: any;
  }> | null;
  conversation?: IConversation | null;
}

export interface IAIFileResponse {
  id: string;
  organization_id: string;
  user_id: string;
  knowledge_base_id?: string | null;
  scope: AIFileScope;
  original_filename: string;
  stored_filename: string;
  mime_type: string;
  file_extension: string;
  file_size_bytes: number;
  storage_provider: string;
  checksum: string;
  processing_status: FileProcessingStatus;
  processing_error?: string | null;
  metadata?: Record<string, any> | null;
  created_at: string;
  updated_at: string;
}

export interface IKnowledgeBaseCreateRequest {
  name: string;
  description?: string | null;
}

export interface IKnowledgeBaseResponse {
  id: string;
  organization_id: string;
  name: string;
  description?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  files?: IAIFileResponse[];
}

export interface IAIConfigCreateRequest {
  provider: AIProvider;
  api_key: string;
  default_model?: string;
  max_tokens?: number;
  temperature?: number;
  is_active?: boolean;
}

export interface IAIConfigUpdateRequest {
  api_key?: string;
  default_model?: string;
  max_tokens?: number;
  temperature?: number;
  is_active?: boolean;
}

export interface IAIConfigResponse {
  id: string;
  organization_id: string;
  provider: AIProvider;
  default_model: string;
  max_tokens: number;
  temperature: number;
  is_active: boolean;
  metadata?: Record<string, any> | null;
  created_at: string;
  updated_at: string;
}

export interface IAIUsageResponse {
  id: string;
  organization_id: string;
  user_id: string;
  conversation_id?: string | null;
  provider: AIProvider;
  model: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost: number;
  duration_ms?: number | null;
  success: boolean;
  error?: string | null;
  metadata?: Record<string, any> | null;
  created_at: string;
}

export interface IAIUsageSummaryResponse {
  total_tokens: number;
  total_cost: number;
  total_requests: number;
  avg_duration_ms: number;
  by_provider: Array<{
    provider: string;
    tokens: number;
    cost: number;
    requests: number;
  }>;
}

export interface IToolSpecResponse {
  name: string;
  description: string;
  category: ToolCategory;
  risk_level: ToolRiskLevel;
  requires_confirmation: boolean;
  parameters: Record<string, any>;
}

export interface IToolCallRequest {
  tool_name: string;
  arguments: Record<string, any>;
  conversation_id?: string | null;
}

export interface IToolConfirmationRequest {
  tool_call_id: string;
  confirm?: boolean;
}

export interface IQueryRequest {
  query: string;
  context?: Record<string, any> | null;
  conversation_id?: string | null;
  use_rag?: boolean;
}

export interface IQueryResponse {
  answer: string;
  sources?: Array<Record<string, any>> | null;
  confidence?: number | null;
  conversation_id?: string | null;
}

export interface StreamChunkPayload {
  type: 'conversation' | 'chunk' | 'complete' | 'error' | 'tool_call';
  content?: string;
  message_id?: string;
  conversation_id?: string;
  title?: string;
  is_new?: boolean;
  error?: string;
  tool_calls?: IAIToolCallResponse[];
}

// Backward compatibility alias
export type IToolCallResponse = IAIToolCallResponse;