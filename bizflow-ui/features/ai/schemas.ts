import { z } from 'zod';

// -----------------------------------------------------------------------------
// Shared enums
// -----------------------------------------------------------------------------

export const aiProviderSchema = z.enum([
  'gemini',
  'openai',
  'anthropic',
]);

export const messageRoleSchema = z.enum([
  'system',
  'user',
  'assistant',
  'tool',
]);

export const conversationStatusSchema = z.enum([
  'active',
  'archived',
  'deleted',
]);

export const aiFileScopeSchema = z.enum([
  'organization',
  'user',
  'conversation',
]);

export const fileProcessingStatusSchema = z.enum([
  'uploaded',
  'processing',
  'completed',
  'failed',
]);

// -----------------------------------------------------------------------------
// Conversation and chat
// -----------------------------------------------------------------------------

export const conversationCreateSchema = z.object({
  title: z
    .string()
    .trim()
    .max(255, 'Title cannot exceed 255 characters')
    .optional()
    .nullable(),

  provider: aiProviderSchema
    .optional()
    .nullable(),

  model: z
    .string()
    .trim()
    .max(100, 'Model cannot exceed 100 characters')
    .optional()
    .nullable(),

  context: z
    .record(z.string(), z.any())
    .optional()
    .nullable(),

  metadata: z
    .record(z.string(), z.any())
    .optional()
    .nullable(),
});

export const conversationUpdateSchema = z.object({
  title: z
    .string()
    .trim()
    .min(1, 'Title cannot be empty')
    .max(255, 'Title cannot exceed 255 characters')
    .optional(),

  status: conversationStatusSchema.optional(),
});

export const chatRequestSchema = z.object({
  message: z
    .string()
    .trim()
    .min(1, 'Message cannot be empty'),

  conversation_id: z
    .string()
    .uuid('Invalid conversation ID')
    .optional()
    .nullable(),

  title: z
    .string()
    .trim()
    .max(255, 'Title cannot exceed 255 characters')
    .optional()
    .nullable(),

  provider: aiProviderSchema
    .optional()
    .nullable(),

  model: z
    .string()
    .trim()
    .max(100, 'Model cannot exceed 100 characters')
    .optional()
    .nullable(),

  context: z
    .record(z.string(), z.any())
    .optional()
    .nullable(),

  file_ids: z
    .array(z.string().uuid('Invalid file ID'))
    .optional()
    .nullable(),

  use_rag: z
    .boolean()
    .default(true),

  stream: z
    .boolean()
    .default(false),
});

// -----------------------------------------------------------------------------
// Document intelligence and knowledge bases
// -----------------------------------------------------------------------------

export const aiFileScopeFormSchema = z.object({
  scope: aiFileScopeSchema.default('organization'),

  knowledge_base_id: z
    .string()
    .uuid('Invalid Knowledge Base ID')
    .optional()
    .nullable(),
});

export const knowledgeBaseCreateSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Name is required')
    .max(255, 'Name cannot exceed 255 characters'),

  description: z
    .string()
    .trim()
    .optional()
    .nullable(),
});

// -----------------------------------------------------------------------------
// AI configuration
// -----------------------------------------------------------------------------

export const aiConfigCreateSchema = z.object({
  provider: aiProviderSchema,

  api_key: z
    .string()
    .min(1, 'API key is required'),

  default_model: z
    .string()
    .trim()
    .min(1, 'Default model is required')
    .default('gemini-3.6-flash'),

  max_tokens: z
    .number()
    .int()
    .min(1)
    .max(100000)
    .default(4096),

  temperature: z
    .number()
    .min(0)
    .max(2)
    .default(0.7),

  is_active: z
    .boolean()
    .default(true),
});

export const aiConfigUpdateSchema = z.object({
  api_key: z
    .string()
    .optional(),

  default_model: z
    .string()
    .trim()
    .optional(),

  max_tokens: z
    .number()
    .int()
    .min(1)
    .max(100000)
    .optional(),

  temperature: z
    .number()
    .min(0)
    .max(2)
    .optional(),

  is_active: z
    .boolean()
    .optional(),
});

// -----------------------------------------------------------------------------
// Tool calls
// -----------------------------------------------------------------------------

export const toolCallRequestSchema = z.object({
  tool_name: z
    .string()
    .trim()
    .min(1, 'Tool name is required'),

  arguments: z.record(
    z.string(),
    z.any()
  ),

  conversation_id: z
    .string()
    .uuid('Invalid conversation ID')
    .optional()
    .nullable(),
});

export const toolConfirmationRequestSchema = z.object({
  tool_call_id: z
    .string()
    .uuid('Valid Tool Call ID is required'),

  confirm: z
    .boolean()
    .default(true),
});

// -----------------------------------------------------------------------------
// Business RAG query
// -----------------------------------------------------------------------------

export const queryRequestSchema = z.object({
  query: z
    .string()
    .trim()
    .min(1, 'Query is required'),

  context: z
    .record(z.string(), z.any())
    .optional()
    .nullable(),

  conversation_id: z
    .string()
    .uuid('Invalid conversation ID')
    .optional()
    .nullable(),

  use_rag: z
    .boolean()
    .default(true),
});

// -----------------------------------------------------------------------------
// Inferred input types
// -----------------------------------------------------------------------------

export type ConversationCreateSchemaInput =
  z.infer<typeof conversationCreateSchema>;

export type ConversationUpdateSchemaInput =
  z.infer<typeof conversationUpdateSchema>;

export type ChatRequestSchemaInput =
  z.infer<typeof chatRequestSchema>;

export type AIFileScopeFormSchemaInput =
  z.infer<typeof aiFileScopeFormSchema>;

export type KnowledgeBaseCreateSchemaInput =
  z.infer<typeof knowledgeBaseCreateSchema>;

export type AIConfigCreateSchemaInput =
  z.infer<typeof aiConfigCreateSchema>;

export type AIConfigUpdateSchemaInput =
  z.infer<typeof aiConfigUpdateSchema>;

export type ToolCallRequestSchemaInput =
  z.infer<typeof toolCallRequestSchema>;

export type ToolConfirmationRequestSchemaInput =
  z.infer<typeof toolConfirmationRequestSchema>;

export type QueryRequestSchemaInput =
  z.infer<typeof queryRequestSchema>;