import { AIProvider } from './types';

export const AI_PROVIDERS: Array<{ label: string; value: AIProvider; defaultModel: string }> = [
  { label: 'Google Gemini', value: 'gemini', defaultModel: 'gemini-3.6-flash' },
  { label: 'OpenAI', value: 'openai', defaultModel: 'gpt-4o' },
  { label: 'Anthropic Claude', value: 'anthropic', defaultModel: 'claude-3-5-sonnet-20240620' },
];

export const DEFAULT_AI_PROVIDER: AIProvider = 'gemini';
export const DEFAULT_AI_MODEL = 'gemini-3.6-flash';

type QueryKeyParams = object;

export const AI_QUERY_KEYS = {
  conversations: (params?: QueryKeyParams) => ['ai', 'conversations', params] as const,
  activeConversations: (params?: QueryKeyParams) =>
    ['ai', 'conversations', 'active', params] as const,
  conversation: (id: string) => ['ai', 'conversations', id] as const,
  messages: (conversationId: string, params?: QueryKeyParams) =>
    ['ai', 'conversations', conversationId, 'messages', params] as const,
  files: (params?: QueryKeyParams) => ['ai', 'files', params] as const,
  file: (id: string) => ['ai', 'files', id] as const,
  knowledgeBases: () => ['ai', 'knowledge-bases'] as const,
  knowledgeBase: (id: string) => ['ai', 'knowledge-bases', id] as const,
  configs: (params?: QueryKeyParams) => ['ai', 'configs', params] as const,
  controlPolicy: () => ['ai', 'control-policy'] as const,
  usage: (params?: QueryKeyParams) => ['ai', 'usage', params] as const,
  usageSummary: (params?: QueryKeyParams) => ['ai', 'usage', 'summary', params] as const,
  tools: () => ['ai', 'tools'] as const,
  toolDetails: (toolName: string) => ['ai', 'tools', toolName] as const,
  approvals: (params?: QueryKeyParams) => ['ai', 'approvals', params] as const,
  approval: (id: string) => ['ai', 'approvals', id] as const,
  health: () => ['ai', 'health'] as const,
};
