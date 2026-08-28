'use client';

import React, { useState, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { cn } from '@/lib/utils';
import { Check, Copy } from 'lucide-react';

interface AIMessageContentProps {
  content: string;
  isStreaming?: boolean;
  className?: string;
}

interface CodeBlockProps {
  language?: string;
  value: string;
}

// Sub-component for code blocks with one-click copy capability
const CodeBlock: React.FC<CodeBlockProps> = React.memo(({ language, value }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!value) return;
    await navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative my-3 rounded-lg border border-neutral-800 bg-neutral-950 text-neutral-50 overflow-hidden text-xs font-mono shadow-xs">
      <div className="flex items-center justify-between px-3 py-1.5 bg-neutral-900/90 border-b border-neutral-800 text-neutral-400 select-none">
        <span className="font-semibold lowercase text-[11px]">
          {language || 'code'}
        </span>
        <button
          onClick={handleCopy}
          type="button"
          className="flex items-center gap-1 hover:text-neutral-100 transition-colors py-0.5 px-1.5 rounded bg-neutral-800/50 hover:bg-neutral-800 text-[11px]"
          aria-label="Copy code block"
        >
          {copied ? (
            <>
              <Check className="h-3 w-3 text-emerald-400" />
              <span className="text-emerald-400 font-medium">Copied</span>
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre className="p-3.5 overflow-x-auto leading-relaxed text-neutral-200">
        <code>{value}</code>
      </pre>
    </div>
  );
});

CodeBlock.displayName = 'CodeBlock';

export const AIMessageContent: React.FC<AIMessageContentProps> = React.memo(({
  content,
  isStreaming = false,
  className,
}) => {
  // Custom component definitions for ReactMarkdown mapping
  const components = useMemo(() => ({
    p: ({ children }: any) => (
      <p className="mb-3 last:mb-0 text-foreground font-bold leading-relaxed text-sm">
        {children}
      </p>
    ),

    strong: ({ children }: any) => (
      <strong className="font-semibold text-foreground tracking-tight">
        {children}
      </strong>
    ),

    em: ({ children }: any) => (
      <em className="italic text-foreground/90">{children}</em>
    ),

    h1: ({ children }: any) => (
      <h1 className="text-base font-bold tracking-tight text-foreground mt-5 mb-2 border-b border-border/60 pb-1">
        {children}
      </h1>
    ),

    h2: ({ children }: any) => (
      <h2 className="text-sm font-bold tracking-tight text-foreground mt-4 mb-2">
        {children}
      </h2>
    ),

    h3: ({ children }: any) => (
      <h3 className="text-xs font-bold text-foreground mt-3 mb-1.5 uppercase tracking-wide">
        {children}
      </h3>
    ),

    ol: ({ children }: any) => (
      <ol className="list-decimal list-outside space-y-1.5 my-3 pl-5 text-foreground font-bold text-sm">
        {children}
      </ol>
    ),

    ul: ({ children }: any) => (
      <ul className="list-disc list-outside space-y-1.5 my-3 pl-5 text-foreground font-bold text-sm">
        {children}
      </ul>
    ),

    li: ({ children }: any) => (
      <li className="leading-relaxed pl-0.5">{children}</li>
    ),

    table: ({ children }: any) => (
      <div className="my-3 w-full overflow-x-auto rounded-md border border-border/80">
        <table className="w-full text-xs text-left border-collapse">{children}</table>
      </div>
    ),

    thead: ({ children }: any) => (
      <thead className="bg-muted/80 text-foreground font-semibold border-b border-border">
        {children}
      </thead>
    ),

    tbody: ({ children }: any) => (
      <tbody className="divide-y divide-border/50">{children}</tbody>
    ),

    tr: ({ children }: any) => (
      <tr className="hover:bg-muted/30 transition-colors">{children}</tr>
    ),

    th: ({ children }: any) => (
      <th className="px-3 py-2 font-semibold text-foreground">{children}</th>
    ),

    td: ({ children }: any) => (
      <td className="px-3 py-2 text-foreground/90 font-bold">{children}</td>
    ),

    hr: () => <hr className="my-4 border-border/60" />,

    blockquote: ({ children }: any) => (
      <blockquote className="border-l-2 border-primary/70 pl-3.5 italic font-bold text-muted-foreground my-3 bg-muted/20 py-1 rounded-r-sm">
        {children}
      </blockquote>
    ),

    a: ({ href, children }: any) => (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="text-primary font-semibold underline underline-offset-4 hover:opacity-80 transition-opacity"
      >
        {children}
      </a>
    ),

    code: ({ className, children, ...props }: any) => {
      const match = /language-(\w+)/.exec(className || '');
      const codeString = String(children).replace(/\n$/, '');
      const isInline = !match && !codeString.includes('\n');

      return isInline ? (
        <code
          className="bg-muted/70 px-1.5 py-0.5 rounded text-xs font-mono font-semibold text-foreground border border-border/50"
          {...props}
        >
          {children}
        </code>
      ) : (
        <CodeBlock language={match?.[1]} value={codeString} />
      );
    },
  }), []);

  return (
    <div className={cn('relative text-sm leading-relaxed text-foreground font-bold select-text', className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {content}
      </ReactMarkdown>

      {/* Streaming Cursor Indicator */}
      {isStreaming && (
        <span
          className="inline-block w-2 h-4 ml-1 bg-primary/80 animate-pulse align-middle rounded-xs"
          aria-label="Generating response"
        />
      )}
    </div>
  );
});

AIMessageContent.displayName = 'AIMessageContent';