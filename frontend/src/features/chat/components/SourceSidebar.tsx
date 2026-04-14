import { motion } from "framer-motion";
import type { SourceChunk } from "../../../types/chat";

type Props = { sources: SourceChunk[] };

export const SourceSidebar = ({ sources }: Props) => {
  return (
    <aside
      className="hidden h-full min-h-0 w-[300px] shrink-0 flex-col overflow-hidden border-l border-border bg-sidebar lg:flex"
      aria-label="Retrieved sources"
    >
      <div className="shrink-0 border-b border-border px-4 py-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-muted">Sources</h2>
        <p className="mt-0.5 text-[11px] text-muted">Chunks used for the last reply</p>
      </div>
      <div className="chat-scroll min-h-0 flex-1 overflow-y-auto overscroll-y-contain p-3">
        {sources.length === 0 ? (
          <p className="px-1 text-sm leading-relaxed text-muted">No sources yet. Send a message after indexing.</p>
        ) : (
          <ul className="space-y-2">
            {sources.map((item, i) => (
              <motion.li
                key={item.id}
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.03 }}
                className="rounded-xl border border-border bg-bg-elevated/80 p-3 text-[13px] leading-snug shadow-sm"
              >
                <p className="text-[10px] font-medium uppercase tracking-wide text-muted">
                  {item.metadata.source_id ?? item.id.slice(0, 8)}
                </p>
                <p className="mt-2 line-clamp-6 text-text">{item.text}</p>
              </motion.li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
};
