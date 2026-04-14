import { Outlet } from "react-router-dom";
import { ThemeToggle } from "../ui/ThemeToggle";

export const AppShell = () => {
  return (
    <div className="flex h-dvh max-h-dvh min-h-0 overflow-hidden bg-bg">
      {/* Sidebar — fixed viewport height; inner scroll only */}
      <aside className="hidden h-full min-h-0 w-[260px] shrink-0 flex-col overflow-hidden border-r border-border bg-sidebar md:flex">
        <div className="flex h-14 items-center gap-2 border-b border-border px-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-accent/90 to-emerald-700 text-xs font-bold text-white shadow-sm">
            R
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-text">RAG Agent</p>
            <p className="truncate text-[11px] text-muted">Knowledge + LLM</p>
          </div>
        </div>
        <div className="flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto overscroll-contain p-2">
          <div className="rounded-lg border border-border/80 bg-bg-elevated/50 px-3 py-2 text-xs text-muted">
            Retrieval-augmented answers with source citations. Streaming responses.
          </div>
        </div>
        <div className="border-t border-border p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs text-muted">Appearance</span>
            <ThemeToggle />
          </div>
        </div>
      </aside>

      {/* Main chat surface — full bleed */}
      <main className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
};
