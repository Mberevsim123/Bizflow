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
  | 'confirmation_pending'
  | 'executing'
  | 'success'
  | 'error'
  | 'timeout'
  | 'unauthorized'
  | 'completed'
  | 'failed'
  | 'cancelled';
export type ToolRiskLevel = 'low' | 'medium' | 'high' | 'critical';
export type ActionRisk = 'R0' | 'R1' | 'R2' | 'R3' | 'R4' | 'R5';
export type AIApprovalStatus = 'pending' | 'approved' | 'rejected' | 'expired' | 'executed';
export type ToolCategory =
  | 'crm'
  | 'sales'
  | 'inventory'
  | 'purchasing'
  | 'catalog'
  | 'analytics'
  | 'audit'
  | 'finance'
  | 'payments'
  | 'billing'
  | 'integrations'
  | 'marketplace'
  | 'admin'
  | 'document'
  | 'read';

export interface AIUIContext {
  [key: string]: unknown;
  route?: string;
  route_id?: string;
  module?: string;
  domain?: string;
  resource?: string;
  action?: string;
  resource_id?: string;
  selected_resource_id?: string;
  selected_resource_ids?: string[];
  form_context?: Record<string, unknown>;
}

export interface AIAgentRouteMetadata {
  agent_id?: string;
  domain?: string;
  intent?: string;
  confidence?: string;
  reason?: string;
  allowed_tools?: string[];
}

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
    [key: string]: unknown;
  } | null;
  tool_calls?: Array<{
    id?: string;
    tool_name?: string;
    name?: string;
    arguments?: Record<string, unknown>;
    args?: Record<string, unknown>;
    [key: string]: unknown;
  }> | null;
  is_summary?: boolean;
  metadata?: (Record<string, unknown> & {
    agent?: AIAgentRouteMetadata;
    collaborating_agents?: AIAgentRouteMetadata[];
  }) | null;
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
  context?: Record<string, unknown> | null;
  metadata?: Record<string, unknown> | null;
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
  context?: Record<string, unknown> | null;
  metadata?: Record<string, unknown> | null;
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
  context?: Record<string, unknown> | null;
  file_ids?: string[] | null;
  use_rag?: boolean;
  stream?: boolean;
}

export interface IAIToolCallResponse {
  id: string;
  organization_id?: string;
  user_id?: string;
  conversation_id?: string;
  message_id?: string | null;
  tool_name: string;
  arguments?: Record<string, unknown>;
  status: ToolExecutionStatus;
  result?: Record<string, unknown> | null;
  error?: string | null;
  duration_ms?: number | null;
  requires_user_confirmation?: boolean;
  metadata?: Record<string, unknown> | null;
  created_at?: string;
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
    [key: string]: unknown;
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
  metadata?: Record<string, unknown> | null;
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
  metadata?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface IAIControlPolicyResponse {
  id: string;
  organization_id: string;
  ai_enabled: boolean;
  analytics_enabled: boolean;
  recommendations_enabled: boolean;
  catalog_actions_enabled: boolean;
  inventory_actions_enabled: boolean;
  purchasing_actions_enabled: boolean;
  finance_actions_enabled: boolean;
  autonomous_actions_enabled: boolean;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export type IAIControlPolicyUpdateRequest = Partial<
  Pick<
    IAIControlPolicyResponse,
    | 'ai_enabled'
    | 'analytics_enabled'
    | 'recommendations_enabled'
    | 'catalog_actions_enabled'
    | 'inventory_actions_enabled'
    | 'purchasing_actions_enabled'
    | 'finance_actions_enabled'
    | 'autonomous_actions_enabled'
    | 'metadata'
  >
>;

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
  metadata?: Record<string, unknown> | null;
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
  parameters: Record<string, unknown>;
}

export interface IToolCallRequest {
  tool_name: string;
  arguments: Record<string, unknown>;
  conversation_id?: string | null;
}

export interface IToolConfirmationRequest {
  tool_call_id: string;
  confirm?: boolean;
}

export interface IAIApprovalDecisionRequest {
  approve: boolean;
  reason?: string | null;
}

export interface IAIApprovalResponse {
  id: string;
  organization_id: string;
  business_scope_id: string;
  tool_call_id: string;
  conversation_id: string;
  requested_by_user_id: string;
  approved_by_user_id?: string | null;
  agent_id?: string | null;
  agent_version: string;
  request_id?: string | null;
  proposed_action: string;
  resource_type?: string | null;
  resource_id?: string | null;
  arguments: Record<string, unknown>;
  risk_level: ActionRisk;
  status: AIApprovalStatus;
  result?: Record<string, unknown> | null;
  rejection_reason?: string | null;
  expires_at: string;
  approved_at?: string | null;
  executed_at?: string | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface IQueryRequest {
  query: string;
  context?: Record<string, unknown> | null;
  conversation_id?: string | null;
  use_rag?: boolean;
}

export interface IQueryResponse {
  answer: string;
  sources?: Array<Record<string, unknown>> | null;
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
