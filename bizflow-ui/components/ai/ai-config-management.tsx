'use client';

import React, { useState } from 'react';
import { useAIConfigs, useAIControlPolicy, useCreateAIConfig, useDeleteAIConfig, useUpdateAIControlPolicy } from '@/features/ai/hooks';
import { AI_PROVIDERS, DEFAULT_AI_MODEL, DEFAULT_AI_PROVIDER } from '@/features/ai/constants';
import { AIProvider, IAIConfigResponse } from '@/features/ai/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { Trash2, Key, Settings, Loader2, Sparkles } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

const CONTROL_SWITCHES = [
  ['ai_enabled', 'AI enabled'],
  ['analytics_enabled', 'Analytics enabled'],
  ['recommendations_enabled', 'Recommendations enabled'],
  ['catalog_actions_enabled', 'Catalog actions enabled'],
  ['inventory_actions_enabled', 'Inventory actions enabled'],
  ['purchasing_actions_enabled', 'Purchasing actions enabled'],
  ['finance_actions_enabled', 'Finance actions enabled'],
  ['autonomous_actions_enabled', 'Autonomous actions enabled'],
] as const;

function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

export const AIConfigManagement: React.FC = () => {
  const { data: configsData, isLoading } = useAIConfigs();
  const { data: controlPolicyData, isLoading: isControlPolicyLoading } = useAIControlPolicy();
  const createConfig = useCreateAIConfig();
  const deleteConfig = useDeleteAIConfig();
  const updateControlPolicy = useUpdateAIControlPolicy();
  const { toast } = useToast();

  const [provider, setProvider] = useState<AIProvider>(DEFAULT_AI_PROVIDER);
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState(DEFAULT_AI_MODEL);

  // Safely extract configs array from APIResponse wrapper or pagination structure
  const rawData = configsData?.data as IAIConfigResponse[] | { items?: IAIConfigResponse[] } | undefined;
  const configs: IAIConfigResponse[] = Array.isArray(rawData)
    ? rawData
    : Array.isArray(rawData?.items)
    ? rawData.items
    : [];
  const controlPolicy = controlPolicyData?.data;

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiKey.trim()) {
      toast.error('Validation Error', 'API Key is required.');
      return;
    }

    try {
      await createConfig.mutateAsync({
        provider,
        api_key: apiKey.trim(),
        default_model: model.trim() || DEFAULT_AI_MODEL,
      });

      toast.success('Configuration Saved', `${provider.toUpperCase()} API key configured successfully.`);
      setApiKey('');
    } catch (err: unknown) {
      toast.error('Save Failed', getErrorMessage(err, 'Could not save AI provider configuration'));
    }
  };

  const handleDelete = async (id: string, providerName: string) => {
    try {
      await deleteConfig.mutateAsync(id);
      toast.success('Configuration Removed', `${providerName.toUpperCase()} configuration deleted.`);
    } catch (err: unknown) {
      toast.error('Delete Failed', getErrorMessage(err, 'Could not delete configuration'));
    }
  };

  const handleControlChange = async (
    key: (typeof CONTROL_SWITCHES)[number][0],
    checked: boolean
  ) => {
    try {
      await updateControlPolicy.mutateAsync({ [key]: checked });
      toast.success('AI Control Center Updated');
    } catch (err: unknown) {
      toast.error('Update Failed', getErrorMessage(err, 'Could not update AI control policy'));
    }
  };

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Provider Configurations</h1>
          <p className="text-sm text-muted-foreground">
            Manage organization API keys and default language models for BizFlow AI.
          </p>
        </div>
      </div>

      <Card className="border border-border/70 shadow-xs">
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Settings className="h-4 w-4 text-primary" /> AI Control Center
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isControlPolicyLoading || !controlPolicy ? (
            <div className="py-6 text-sm text-muted-foreground animate-pulse">
              Loading AI controls...
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {CONTROL_SWITCHES.map(([key, label]) => (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-md border border-border/60 bg-muted/20 px-3 py-2"
                >
                  <span className="text-sm font-medium text-foreground">{label}</span>
                  <Switch
                    checked={Boolean(controlPolicy[key])}
                    disabled={updateControlPolicy.isPending}
                    onCheckedChange={(checked) => handleControlChange(key, checked)}
                    aria-label={label}
                  />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="border border-border/70 shadow-xs">
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Key className="h-4 w-4 text-primary" /> Add Provider Credentials
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
            <div>
              <label className="text-xs font-medium mb-1.5 block text-foreground">
                Provider
              </label>
              <select
                value={provider}
                onChange={(e) => {
                  const p = e.target.value as AIProvider;
                  setProvider(p);
                  const matched = AI_PROVIDERS.find((item) => item.value === p);
                  setModel(matched?.defaultModel || DEFAULT_AI_MODEL);
                }}
                className="w-full h-9 rounded-md border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/20"
              >
                {AI_PROVIDERS.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-medium mb-1.5 block text-foreground">
                Default Model
              </label>
              <Input
                value={model}
                onChange={(e) => setModel(e.target.value)}
                placeholder="e.g. gemini-2.5-flash"
                className="h-9 text-sm"
              />
            </div>

            <div>
              <label className="text-xs font-medium mb-1.5 block text-foreground">
                API Key
              </label>
              <Input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="sk-..."
                className="h-9 text-sm"
              />
            </div>

            <Button type="submit" disabled={createConfig.isPending} className="h-9">
              {createConfig.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" /> Saving...
                </>
              ) : (
                'Save Config'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>

      {isLoading ? (
        <div className="p-8 text-center text-sm text-muted-foreground animate-pulse">
          Loading configurations...
        </div>
      ) : configs.length === 0 ? (
        <Card className="border border-border/60">
          <CardContent className="py-12 text-center text-sm text-muted-foreground space-y-2">
            <Sparkles className="h-8 w-8 text-primary/40 mx-auto" />
            <p className="font-medium text-foreground">No AI configurations found</p>
            <p className="text-xs text-muted-foreground">
              Add a provider configuration above to enable custom AI API credentials for your organization.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {configs.map((cfg) => (
            <Card key={cfg.id} className="border border-border/70 shadow-xs hover:border-border transition-colors">
              <CardContent className="pt-6 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="flex items-center space-x-2">
                    <Settings className="h-4 w-4 text-primary" />
                    <span className="font-semibold uppercase text-sm font-mono tracking-wider">
                      {cfg.provider}
                    </span>
                  </div>
                  <Badge variant={cfg.is_active ? 'default' : 'secondary'} className="text-[10px]">
                    {cfg.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </div>

                <div className="text-xs space-y-1.5 text-muted-foreground font-mono bg-muted/40 p-2.5 rounded-lg border border-border/40">
                  <div className="flex justify-between">
                    <span>Model:</span>
                    <span className="text-foreground font-medium">{cfg.default_model}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Max Tokens:</span>
                    <span className="text-foreground font-medium">{cfg.max_tokens}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Temperature:</span>
                    <span className="text-foreground font-medium">{cfg.temperature}</span>
                  </div>
                </div>

                <div className="pt-2 border-t border-border/50 flex justify-end">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(cfg.id, cfg.provider)}
                    disabled={deleteConfig.isPending}
                    className="text-destructive hover:text-destructive hover:bg-destructive/10 h-8 px-2 text-xs"
                  >
                    <Trash2 className="h-3.5 w-3.5 mr-1" /> Delete
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
