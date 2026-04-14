import http from "./http";
import type { HealthResponse, SourceChunk } from "../types/chat";

type StreamHandlers = {
  onSources: (sources: SourceChunk[], sessionId?: string) => void;
  onToken: (token: string) => void;
  onError: (message: string) => void;
  onDone: () => void;
};

export const chatApi = {
  fetchHealth: async () => {
    const { data } = await http.get<HealthResponse>("/health");
    return data;
  },

  ingestText: async (text: string, sourceId: string) => {
    const { data } = await http.post<{ chunks_indexed: number }>("/ingest/text", {
      text,
      source_id: sourceId,
    });
    return data;
  },

  streamChat: async (
    message: string,
    sessionId: string | null,
    useAgent: boolean,
    handlers: StreamHandlers,
  ) => {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({
        message,
        session_id: sessionId,
        stream: true,
        use_agent: useAgent,
      }),
    });

    if (!response.ok || !response.body) {
      handlers.onError(`HTTP ${response.status}`);
      handlers.onDone();
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let settled = false;
    const endOnce = () => {
      if (settled) return;
      settled = true;
      handlers.onDone();
    };
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const eventBlock of events) {
          const lines = eventBlock.split("\n");
          let event = "";
          const payloadLines: string[] = [];
          for (const line of lines) {
            if (line.startsWith("event:")) event = line.slice(6).trim();
            if (line.startsWith("data:")) payloadLines.push(line.slice(5).trim());
          }
          if (!event || payloadLines.length === 0) continue;
          try {
            const payload = JSON.parse(payloadLines.join(""));
            if (event === "sources") {
              handlers.onSources(payload.sources ?? [], payload.session_id);
            } else if (event === "token") {
              handlers.onToken(payload.t ?? "");
            } else if (event === "error") {
              handlers.onError(payload.message ?? "Unknown error");
            } else if (event === "done") {
              endOnce();
            }
          } catch {
            // ignore malformed payload
          }
        }
      }
    } finally {
      endOnce();
    }
  },
};
