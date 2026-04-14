export type SourceChunk = {
  id: string;
  text: string;
  score?: number | null;
  metadata: Record<string, string>;
};

export type ChatRole = "user" | "assistant";

export type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
  streaming?: boolean;
  error?: boolean;
  createdAt: string;
};

export type HealthResponse = {
  llm_provider?: string;
  llm_model?: string;
  llm_reachable?: boolean;
  chroma_documents: number;
};
