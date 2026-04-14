import { useState } from "react";
import { useForm } from "react-hook-form";
import { motion, AnimatePresence } from "framer-motion";
import { useAppDispatch, useAppSelector } from "../../../hooks/redux";
import { ingestKnowledge, sendChatMessage } from "../chatSlice";

type MessageForm = { message: string };
type IngestForm = { ingest: string };

export const ChatComposer = () => {
  const dispatch = useAppDispatch();
  const isStreaming = useAppSelector((state) => state.chat.isStreaming);
  const isIngesting = useAppSelector((state) => state.chat.isIngesting);
  const [knowledgeOpen, setKnowledgeOpen] = useState(false);

  const messageForm = useForm<MessageForm>({ defaultValues: { message: "" } });
  const ingestForm = useForm<IngestForm>({ defaultValues: { ingest: "" } });

  const onSend = messageForm.handleSubmit(async ({ message }) => {
    const text = message.trim();
    if (!text || isStreaming) return;
    messageForm.reset();
    await dispatch(sendChatMessage({ text }));
  });

  const onIngest = ingestForm.handleSubmit(async ({ ingest }) => {
    const text = ingest.trim();
    if (!text || isIngesting) return;
    await dispatch(ingestKnowledge(text));
    ingestForm.reset();
    setKnowledgeOpen(false);
  });

  return (
    <div className="shrink-0 border-t border-border bg-bg px-3 pb-4 pt-3 md:px-6">
      <AnimatePresence>
        {knowledgeOpen && (
          <motion.form
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            onSubmit={onIngest}
            className="mb-3 overflow-hidden rounded-xl border border-border bg-bg-elevated p-3"
          >
            <p className="mb-2 text-xs font-medium text-muted">Add knowledge to the index</p>
            <div className="flex gap-2">
              <textarea
                {...ingestForm.register("ingest")}
                rows={2}
                className="min-h-[72px] flex-1 resize-y rounded-lg border border-border bg-input px-3 py-2 text-sm text-text outline-none ring-0 transition placeholder:text-muted focus:border-accent/50 focus:ring-2 focus:ring-accent/20"
                placeholder="Paste text, notes, or documentation…"
                aria-label="Knowledge text to ingest"
              />
              <button
                type="submit"
                disabled={isIngesting}
                className="rounded-lg bg-accent px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isIngesting ? "…" : "Add"}
              </button>
            </div>
          </motion.form>
        )}
      </AnimatePresence>

      <div className="mx-auto max-w-chat">
        <form
          onSubmit={onSend}
          className="relative flex items-end gap-2 rounded-[var(--radius-chat)] border border-border bg-input px-3 py-2 shadow-composer transition focus-within:border-accent/40 focus-within:ring-2 focus-within:ring-accent/15"
        >
          <button
            type="button"
            onClick={() => setKnowledgeOpen((o) => !o)}
            className="mb-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-muted transition hover:bg-bg-elevated hover:text-text"
            aria-label={knowledgeOpen ? "Close knowledge panel" : "Add knowledge"}
            aria-expanded={knowledgeOpen}
          >
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden>
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
          </button>

          <textarea
            {...messageForm.register("message")}
            rows={1}
            className="max-h-[200px] min-h-[44px] flex-1 resize-none bg-transparent py-2.5 text-[15px] leading-relaxed text-text outline-none placeholder:text-muted"
            placeholder="Message…"
            aria-label="Message"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void onSend();
              }
            }}
          />

          <button
            type="submit"
            disabled={isStreaming}
            className="mb-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent text-white shadow-sm transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Send message"
          >
            {isStreaming ? (
              <span className="h-4 w-4 animate-pulse rounded-full bg-white/80" />
            ) : (
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            )}
          </button>
        </form>
        <p className="mt-2 text-center text-[11px] text-muted">
          RAG Agent can make mistakes. Verify important sources.
        </p>
      </div>
    </div>
  );
};
