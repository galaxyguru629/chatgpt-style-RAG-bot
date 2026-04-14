import { useCallback, useEffect, useMemo, useRef } from "react";
import { motion } from "framer-motion";
import { useAppDispatch, useAppSelector } from "../../../hooks/redux";
import { clearConversation, fetchHealth, setUseAgent } from "../chatSlice";
import { MessageBubble } from "./MessageBubble";
import { ChatComposer } from "./ChatComposer";
import { SourceSidebar } from "./SourceSidebar";

const NEAR_BOTTOM_PX = 140;

export const ChatWindow = () => {
  const dispatch = useAppDispatch();
  const { messages, statusLabel, useAgent, sources, error, isStreaming } = useAppSelector(
    (state) => state.chat,
  );
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const nearBottomRef = useRef(true);

  useEffect(() => {
    void dispatch(fetchHealth());
  }, [dispatch]);

  const updateNearBottom = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const dist = el.scrollHeight - el.scrollTop - el.clientHeight;
    nearBottomRef.current = dist < NEAR_BOTTOM_PX;
  }, []);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    updateNearBottom();
  }, [messages.length, updateNearBottom]);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;

    if (!nearBottomRef.current) return;

    if (isStreaming) {
      el.scrollTo({ top: el.scrollHeight, behavior: "auto" });
    } else {
      el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    }
  }, [messages, isStreaming]);

  const hasMessages = useMemo(() => messages.length > 0, [messages.length]);

  return (
    <div className="flex h-full min-h-0 flex-1 flex-col overflow-hidden bg-bg">
      <header className="flex h-14 shrink-0 items-center justify-between border-b border-border px-3 md:px-4">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-text">{statusLabel}</p>
        </div>
        <div className="flex items-center gap-2">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-xs text-muted transition hover:bg-bg-elevated hover:text-text">
            <input
              checked={useAgent}
              onChange={(e) => dispatch(setUseAgent(e.target.checked))}
              type="checkbox"
              className="accent-accent"
              aria-label="Toggle agent mode"
            />
            <span className="hidden sm:inline">Agent</span>
          </label>
          <button
            type="button"
            onClick={() => dispatch(clearConversation())}
            className="rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted transition hover:bg-bg-elevated hover:text-text"
          >
            New chat
          </button>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 overflow-hidden">
        <div className="relative flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
          <div
            ref={scrollRef}
            onScroll={updateNearBottom}
            className="chat-scroll min-h-0 flex-1 overflow-y-auto overscroll-y-contain"
            role="log"
            aria-live="polite"
            aria-relevant="additions text"
          >
            {!hasMessages ? (
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35 }}
                className="flex min-h-[min(60vh,420px)] flex-col items-center justify-center px-6 pb-24 pt-8 text-center"
              >
                <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-accent/20 to-emerald-600/20 ring-1 ring-border">
                  <svg
                    className="h-8 w-8 text-accent"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    aria-hidden
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={1.5}
                      d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
                    />
                  </svg>
                </div>
                <h2 className="text-2xl font-semibold tracking-tight text-text md:text-3xl">
                  How can I help you today?
                </h2>
                <p className="mt-3 max-w-md text-sm leading-relaxed text-muted">
                  Ask questions about your indexed knowledge. Answers stream smoothly as they arrive.
                </p>
              </motion.div>
            ) : (
              <div className="pb-4">
                {messages.map((message) => (
                  <MessageBubble key={message.id} message={message} />
                ))}
              </div>
            )}
            {error && (
              <div className="mx-auto max-w-chat px-4 py-2 text-center text-sm text-red-500 dark:text-red-400">
                {error}
              </div>
            )}
            <div className="h-px w-full shrink-0" aria-hidden />
          </div>

          <ChatComposer />
        </div>

        <SourceSidebar sources={sources} />
      </div>
    </div>
  );
};
