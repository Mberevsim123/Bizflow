'use client';

import React, { useState, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { cn } from '@/lib/utils';
import { Check, Copy } from 'lucide-react';
import { useSmoothStream } from './use-smooth-stream';
import { copyToClipboard } from '@/lib/copy-to-clipboard';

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
    const succeeded = await copyToClipboard(value);
    if (!succeeded) return;
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="my-4 overflow-hidden rounded-lg border border-border bg-neutral-950 text-xs shadow-sm">
      <div className="flex items-center justify-between border-b border-white/10 bg-white/[0.03] px-3.5 py-2">
        <span className="font-mono text-[11px] font-medium text-neutral-400">
          {language || 'plaintext'}
        </span>
        <button
          onClick={handleCopy}
          type="button"
          className="flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] font-medium text-neutral-400 transition-colors hover:bg-white/5 hover:text-neutral-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-neutral-400"
          aria-label="Copy code block"
        >
          {copied ? (
            <>
              <Check className="h-3 w-3 text-emerald-400" />
              <span className="text-emerald-400">Copied</span>
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre className="overflow-x-auto p-3.5 font-mono leading-relaxed text-neutral-200">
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
  // Custom component definitions for ReactMarkdown mapping.
  // Body copy is regular weight — bold is reserved for `strong` and headings
  // only, so emphasis in the model's response actually reads as emphasis.
  const components = useMemo(() => ({
    p: ({ children }: any) => (
      <p className="mb-3.5 text-[15px] font-normal leading-7 text-foreground last:mb-0">
        {children}
      </p>
    ),

    strong: ({ children }: any) => (
      <strong className="font-semibold text-foreground">{children}</strong>
    ),

    em: ({ children }: any) => (
      <em className="italic text-foreground">{children}</em>
    ),

    h1: ({ children }: any) => (
      <h1 className="mb-3 mt-6 text-[17px] font-semibold leading-snug text-foreground first:mt-0">
        {children}
      </h1>
    ),

    h2: ({ children }: any) => (
      <h2 className="mb-2.5 mt-5 text-[15px] font-semibold leading-snug text-foreground first:mt-0">
        {children}
      </h2>
    ),

    h3: ({ children }: any) => (
      <h3 className="mb-2 mt-4 text-[13px] font-semibold leading-snug text-foreground first:mt-0">
        {children}
      </h3>
    ),

    ol: ({ children }: any) => (
      <ol className="mb-3.5 list-outside list-decimal space-y-1.5 pl-5 text-[15px] font-normal leading-7 text-foreground last:mb-0">
        {children}
      </ol>
    ),

    ul: ({ children }: any) => (
      <ul className="mb-3.5 list-outside list-disc space-y-1.5 pl-5 text-[15px] font-normal leading-7 text-foreground last:mb-0">
        {children}
      </ul>
    ),

    li: ({ children }: any) => <li className="pl-0.5">{children}</li>,

    table: ({ children }: any) => (
      <div className="my-4 w-full overflow-x-auto rounded-lg border border-border">
        <table className="w-full border-collapse text-left text-[13px]">
          {children}
        </table>
      </div>
    ),

    thead: ({ children }: any) => (
      <thead className="border-b border-border bg-muted/60 text-foreground">
        {children}
      </thead>
    ),

    tbody: ({ children }: any) => (
      <tbody className="divide-y divide-border/70">{children}</tbody>
    ),

    tr: ({ children }: any) => (
      <tr className="transition-colors hover:bg-muted/30">{children}</tr>
    ),

    th: ({ children }: any) => (
      <th className="px-3.5 py-2.5 font-medium text-foreground">{children}</th>
    ),

    td: ({ children }: any) => (
      <td className="px-3.5 py-2.5 font-normal text-foreground/90">
        {children}
      </td>
    ),

    hr: () => <hr className="my-5 border-border/70" />,

    blockquote: ({ children }: any) => (
      <blockquote className="my-3.5 rounded-r-sm border-l-2 border-primary/60 bg-muted/20 py-1.5 pl-4 text-[15px] font-normal leading-7 text-muted-foreground">
        {children}
      </blockquote>
    ),

    a: ({ href, children }: any) => (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="font-medium text-primary underline underline-offset-4 transition-opacity hover:opacity-75"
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
          className="rounded-md border border-border/60 bg-muted/60 px-1.5 py-0.5 font-mono text-[13px] font-medium text-foreground"
          {...props}
        >
          {children}
        </code>
      ) : (
        <CodeBlock language={match?.[1]} value={codeString} />
      );
    },
  }), []);

  // Renders at a steady, adaptive pace instead of jumping exactly in
  // step with each network chunk — see use-smooth-stream.ts.
  const displayContent = useSmoothStream(content, isStreaming);

  return (
    <div className={cn('relative select-text text-foreground', className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {displayContent}
      </ReactMarkdown>

      {/* Streaming Cursor Indicator */}
      {isStreaming && (
        <span
          className="ml-0.5 inline-block h-4 w-[2px] translate-y-[3px] animate-pulse bg-foreground/60"
          aria-label="Generating response"
        />
      )}
    </div>
  );
});

AIMessageContent.displayName = 'AIMessageContent';