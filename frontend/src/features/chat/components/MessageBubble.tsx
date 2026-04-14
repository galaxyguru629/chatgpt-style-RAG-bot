import { memo, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";
import "highlight.js/styles/github-dark.css";
import { AnimatePresence, motion } from "framer-motion";
import type { Components } from "react-markdown";
import { cn } from "../../../utils/cn";
import type { ChatMessage } from "../../../types/chat";

type Props = {
  message: ChatMessage;
};

const AssistantAvatar = () => (
  <div
    className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-gradient-to-br from-[#19c37d] to-emerald-700 text-[10px] font-bold uppercase tracking-tighter text-white shadow-md ring-1 ring-white/10"
    aria-hidden
  >
    AI
  </div>
);

function PreWithCopy({
  children,
  className,
  // eslint-disable-next-line @typescript-eslint/no-unused-vars -- react-markdown passes mdast node
  node: _node,
  ...props
}: React.ComponentProps<"pre"> & { node?: unknown }) {
  const ref = useRef<HTMLPreElement>(null);
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    const text = ref.current?.innerText ?? "";
    if (!text) return;
    await navigator.clipboard.writeText(text);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="group/pre relative my-4 overflow-hidden rounded-xl border border-border shadow-sm">
      <div className="flex items-center justify-end gap-2 border-b border-white/5 bg-[#161b22] px-3 py-1.5">
        <button
          type="button"
          onClick={copy}
          className="rounded-md px-2 py-1 text-[11px] font-medium text-zinc-400 transition hover:bg-white/5 hover:text-zinc-100"
        >
          {copied ? "Copied" : "Copy code"}
        </button>
      </div>
      <pre
        ref={ref}
        className={cn(
          "overflow-x-auto bg-[#0d1117] p-4 text-[13px] leading-relaxed [&_code]:!bg-transparent [&_code]:p-0",
          className,
        )}
        {...props}
      >
        {children}
      </pre>
    </div>
  );
}

const MessageBubbleView = ({ message }: Props) => {
  const [copied, setCopied] = useState(false);
  const isAssistant = message.role === "assistant";
  const showStreamCursor = Boolean(isAssistant && message.streaming && !message.error);

  const copyAll = async () => {
    if (!message.content) return;
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  };

  const markdownComponents: Components = useMemo(
    () => ({
      pre: ({ children, className, ...props }) => (
        <PreWithCopy className={className} {...props}>
          {children}
        </PreWithCopy>
      ),
      code: (props) => {
        const { className, children, node, ...rest } = props;
        void node;
        const match = /language-(\w+)/.exec(className ?? "");
        const isBlock = Boolean(match);
        if (!isBlock) {
          return (
            <code
              className="rounded-md bg-bg-elevated px-1.5 py-0.5 font-mono text-[0.8125rem] text-text"
              {...rest}
            >
              {children}
            </code>
          );
        }
        return (
          <code className={className} {...rest}>
            {children}
          </code>
        );
      },
    }),
    [],
  );

  if (!isAssistant) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 4 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.18 }}
        className="flex w-full justify-end px-3 py-4 md:px-8"
      >
        <div className="max-w-[min(85%,32rem)] rounded-[1.25rem] bg-surface-user px-5 py-3 text-[0.9375rem] leading-[1.7] text-text shadow-[0_1px_2px_rgba(0,0,0,0.06)]">
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.article
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18 }}
      className="group/msg w-full border-b border-border/50 bg-surface-assistant dark:border-border/30 dark:bg-[#444654]/30"
      role="article"
      aria-label="Assistant message"
    >
      <div className="mx-auto flex max-w-chat gap-5 px-3 py-7 md:px-10">
        <AssistantAvatar />
        <div className="min-w-0 flex-1">
          <div
            className={cn(
              "text-[0.9375rem] leading-[1.75] text-text",
              message.error && "text-red-500 dark:text-red-400",
            )}
          >
            {message.streaming ? (
              <div className="prose-chat whitespace-pre-wrap break-words [word-break:break-word]">
                {message.content}
                {showStreamCursor && <span className="stream-cursor" aria-hidden />}
              </div>
            ) : (
              <div className="prose-chat animate-fade-in">
                <ReactMarkdown rehypePlugins={[rehypeHighlight]} components={markdownComponents}>
                  {message.content || "\u00a0"}
                </ReactMarkdown>
              </div>
            )}
          </div>

          {Boolean(message.content) && !message.streaming && (
            <div className="mt-4 flex items-center gap-3 opacity-0 transition-opacity duration-200 group-hover/msg:opacity-100 md:opacity-100">
              <button
                type="button"
                onClick={copyAll}
                className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted transition hover:bg-bg-elevated hover:text-text"
              >
                <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden>
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                  />
                </svg>
                {copied ? "Copied" : "Copy"}
              </button>
              <AnimatePresence>
                {copied && (
                  <motion.span
                    initial={{ opacity: 0, x: -4 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0 }}
                    className="text-xs text-accent"
                  >
                    Copied to clipboard
                  </motion.span>
                )}
              </AnimatePresence>
            </div>
          )}
        </div>
      </div>
    </motion.article>
  );
};

export const MessageBubble = memo(MessageBubbleView);
