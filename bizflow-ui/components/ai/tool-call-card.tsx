'use client';

import React from 'react';
import { Wrench, CheckCircle, XCircle, AlertTriangle, Check } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ToolExecutionStatus } from '@/features/ai/types';

interface ToolCallCardProps {
  toolCall: {
    id?: string;
    tool_call_id?: string;
    tool_name?: string;
    name?: string;
    arguments?: Record<string, unknown>;
    args?: Record<string, unknown>;
    status?: ToolExecutionStatus | string;
    result?: Record<string, unknown>;
    error?: string;
  };
  onConfirm?: (toolCallId: string, confirm: boolean) => void;
  isConfirming?: boolean;
}

export const ToolCallCard: React.FC<ToolCallCardProps> = ({
  toolCall,
  onConfirm,
  isConfirming,
}) => {
  const toolId = toolCall.id || toolCall.tool_call_id;
  const name = toolCall.tool_name || toolCall.name || 'Unknown Action';
  const args = toolCall.arguments || toolCall.args;
  const status = toolCall.status || 'pending';

  const isPendingConfirmation = status === 'confirmation_required' || (toolId && onConfirm && status === 'pending');
  const isCompleted = status === 'completed';
  const isCancelled = status === 'cancelled';
  const isFailed = status === 'failed';

  return (
    <div className="p-3 my-2 bg-card border border-border/70 rounded-xl text-xs space-y-2.5 font-mono shadow-xs transition-all">
      {/* Header Bar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <div className="h-6 w-6 rounded-md bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-500">
            <Wrench className="h-3.5 w-3.5" />
          </div>
          <span className="font-semibold text-foreground text-xs">
            {name}
          </span>
        </div>

        {/* Status Badges */}
        {isPendingConfirmation && (
          <Badge variant="outline" className="text-[10px] bg-amber-500/10 text-amber-600 border-amber-500/30 font-sans font-medium">
            <AlertTriangle className="h-3 w-3 mr-1 text-amber-500" />
            Approval Required
          </Badge>
        )}
        {isCompleted && (
          <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-600 border-emerald-500/30 font-sans font-medium">
            <Check className="h-3 w-3 mr-1 text-emerald-500" />
            Executed
          </Badge>
        )}
        {isCancelled && (
          <Badge variant="outline" className="text-[10px] bg-muted text-muted-foreground font-sans">
            Cancelled
          </Badge>
        )}
        {isFailed && (
          <Badge variant="outline" className="text-[10px] bg-destructive/10 text-destructive border-destructive/30 font-sans">
            Failed
          </Badge>
        )}
      </div>

      {/* Arguments Payload Inspector */}
      {args && Object.keys(args).length > 0 && (
        <div className="space-y-1">
          <span className="text-[10px] text-muted-foreground font-sans uppercase tracking-wider font-semibold">
            Parameters
          </span>
          <pre className="p-2.5 bg-muted/60 border border-border/40 rounded-lg text-[11px] overflow-x-auto text-foreground leading-relaxed">
            {JSON.stringify(args, null, 2)}
          </pre>
        </div>
      )}

      {/* Result / Output Feedback */}
      {toolCall.result && (
        <div className="space-y-1">
          <span className="text-[10px] text-emerald-600 font-sans uppercase tracking-wider font-semibold">
            Execution Result
          </span>
          <pre className="p-2.5 bg-emerald-500/5 border border-emerald-500/20 rounded-lg text-[11px] overflow-x-auto text-emerald-700 leading-relaxed">
            {JSON.stringify(toolCall.result, null, 2)}
          </pre>
        </div>
      )}

      {/* Error Feedback */}
      {toolCall.error && (
        <div className="p-2 bg-destructive/10 border border-destructive/30 rounded-lg text-[11px] text-destructive font-sans">
          {toolCall.error}
        </div>
      )}

      {/* Human-in-the-Loop Action Approval Controls */}
      {isPendingConfirmation && toolId && onConfirm && (
        <div className="flex items-center gap-2 pt-1">
          <Button
            size="sm"
            onClick={() => onConfirm(toolId, true)}
            disabled={isConfirming}
            className="flex-1 h-8 text-xs bg-amber-600 hover:bg-amber-500 text-white font-sans font-medium shadow-xs"
          >
            <CheckCircle className="h-3.5 w-3.5 mr-1.5" />
            {isConfirming ? 'Executing...' : 'Approve & Run'}
          </Button>

          <Button
            size="sm"
            variant="outline"
            onClick={() => onConfirm(toolId, false)}
            disabled={isConfirming}
            className="h-8 text-xs text-muted-foreground hover:text-foreground font-sans"
          >
            <XCircle className="h-3.5 w-3.5 mr-1" />
            Reject
          </Button>
        </div>
      )}
    </div>
  );
};
