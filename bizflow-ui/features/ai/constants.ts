import { AIProvider } from './types';

export const AI_PROVIDERS: Array<{ label: string; value: AIProvider; defaultModel: string }> = [
  { label: 'Google Gemini', value: 'gemini', defaultModel: 'gemini-3.6-flash' },
  { label: 'OpenAI', value: 'openai', defaultModel: 'gpt-4o' },
  { label: 'Anthropic Claude', value: 'anthropic', defaultModel: 'claude-3-5-sonnet-20240620' },
];

export const DEFAULT_AI_PROVIDER: AIProvider = 'gemini';
export const DEFAULT_AI_MODEL = 'gemini-3.6-flash';

export const AI_QUERY_KEYS = {
  conversations: (params?: Record<string, any>) => ['ai', 'conversations', params] as const,
  activeConversations: (params?: Record<string, any>) =>
    ['ai', 'conversations', 'active', params] as const,
  conversation: (id: string) => ['ai', 'conversations', id] as const,
  messages: (conversationId: string, params?: Record<string, any>) =>
    ['ai', 'conversations', conversationId, 'messages', params] as const,
  files: (params?: Record<string, any>) => ['ai', 'files', params] as const,
  file: (id: string) => ['ai', 'files', id] as const,
  knowledgeBases: () => ['ai', 'knowledge-bases'] as const,
  knowledgeBase: (id: string) => ['ai', 'knowledge-bases', id] as const,
  configs: (params?: Record<string, any>) => ['ai', 'configs', params] as const,
  usage: (params?: Record<string, any>) => ['ai', 'usage', params] as const,
  usageSummary: (params?: Record<string, any>) => ['ai', 'usage', 'summary', params] as const,
  tools: () => ['ai', 'tools'] as const,
  toolDetails: (toolName: string) => ['ai', 'tools', toolName] as const,
  health: () => ['ai', 'health'] as const,
};