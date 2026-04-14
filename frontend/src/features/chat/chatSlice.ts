import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { chatApi } from "../../services/chatApi";
import storage from "../../utils/storage";
import type { ChatMessage, HealthResponse, SourceChunk } from "../../types/chat";
import type { RootState } from "../../app/store";

type ChatState = {
  sessionId: string | null;
  messages: ChatMessage[];
  sources: SourceChunk[];
  statusLabel: string;
  isStreaming: boolean;
  isIngesting: boolean;
  useAgent: boolean;
  error: string | null;
};

type PersistedChat = {
  sessionId: string | null;
  messages: ChatMessage[];
  useAgent: boolean;
};

const persisted = storage.get<PersistedChat>("chat-state", {
  sessionId: null,
  messages: [],
  useAgent: false,
});

const initialState: ChatState = {
  sessionId: persisted.sessionId,
  messages: persisted.messages,
  sources: [],
  statusLabel: "Checking model status...",
  isStreaming: false,
  isIngesting: false,
  useAgent: persisted.useAgent,
  error: null,
};

const persistChat = (state: ChatState) => {
  storage.set("chat-state", {
    sessionId: state.sessionId,
    messages: state.messages.slice(-100),
    useAgent: state.useAgent,
  });
};

export const fetchHealth = createAsyncThunk("chat/fetchHealth", async () => chatApi.fetchHealth());

export const ingestKnowledge = createAsyncThunk(
  "chat/ingestKnowledge",
  async (text: string, { rejectWithValue }) => {
    try {
      return await chatApi.ingestText(text, `paste-${Date.now()}`);
    } catch (error) {
      return rejectWithValue(error instanceof Error ? error.message : "Failed to ingest text");
    }
  },
);

export const sendChatMessage = createAsyncThunk<void, { text: string }, { state: RootState }>(
  "chat/sendMessage",
  async ({ text }, { getState, dispatch }) => {
    const state = getState().chat;
    const assistantId = crypto.randomUUID();
    dispatch(addUserMessage(text));
    dispatch(addAssistantPlaceholder(assistantId));

    const MAX_CHARS_PER_FRAME = 72;
    let tokenBuffer = "";
    let rafId: number | null = null;

    const flushTokenBuffer = () => {
      rafId = null;
      if (tokenBuffer.length === 0) return;
      const chunk =
        tokenBuffer.length <= MAX_CHARS_PER_FRAME
          ? tokenBuffer
          : tokenBuffer.slice(0, MAX_CHARS_PER_FRAME);
      tokenBuffer = tokenBuffer.slice(chunk.length);
      dispatch(appendAssistantToken({ id: assistantId, token: chunk }));
      if (tokenBuffer.length > 0) {
        rafId = requestAnimationFrame(flushTokenBuffer);
      }
    };

    const scheduleFlush = () => {
      if (rafId == null) {
        rafId = requestAnimationFrame(flushTokenBuffer);
      }
    };

    const queueToken = (token: string) => {
      tokenBuffer += token;
      scheduleFlush();
    };

    const flushAndFinalize = () => {
      if (rafId != null) {
        cancelAnimationFrame(rafId);
        rafId = null;
      }
      if (tokenBuffer.length > 0) {
        dispatch(appendAssistantToken({ id: assistantId, token: tokenBuffer }));
        tokenBuffer = "";
      }
    };

    await chatApi.streamChat(text, state.sessionId, state.useAgent, {
      onSources: (sources, sessionId) => {
        dispatch(setSources(sources));
        if (sessionId) dispatch(setSessionId(sessionId));
      },
      onToken: (token) => queueToken(token),
      onError: (message) => {
        flushAndFinalize();
        dispatch(markAssistantError({ id: assistantId, message }));
      },
      onDone: () => {
        flushAndFinalize();
        dispatch(finalizeAssistantMessage(assistantId));
      },
    });
  },
);

const chatSlice = createSlice({
  name: "chat",
  initialState,
  reducers: {
    setSessionId(state, action: { payload: string }) {
      state.sessionId = action.payload;
      persistChat(state);
    },
    setUseAgent(state, action: { payload: boolean }) {
      state.useAgent = action.payload;
      persistChat(state);
    },
    setSources(state, action: { payload: SourceChunk[] }) {
      state.sources = action.payload;
    },
    addUserMessage(state, action: { payload: string }) {
      state.messages.push({
        id: crypto.randomUUID(),
        role: "user",
        content: action.payload,
        createdAt: new Date().toISOString(),
      });
      state.error = null;
      state.sources = [];
      state.isStreaming = true;
      persistChat(state);
    },
    addAssistantPlaceholder(state, action: { payload: string }) {
      state.messages.push({
        id: action.payload,
        role: "assistant",
        content: "",
        streaming: true,
        createdAt: new Date().toISOString(),
      });
      persistChat(state);
    },
    appendAssistantToken(state, action: { payload: { id: string; token: string } }) {
      const message = state.messages.find((item) => item.id === action.payload.id);
      if (!message) return;
      message.content += action.payload.token;
      message.streaming = true;
      /* Intentionally no persist here — avoids disk thrash; saved on finalize */
    },
    markAssistantError(state, action: { payload: { id: string; message: string } }) {
      const message = state.messages.find((item) => item.id === action.payload.id);
      if (!message) return;
      message.error = true;
      message.streaming = false;
      message.content = message.content ? `${message.content}\n\n${action.payload.message}` : action.payload.message;
      state.error = action.payload.message;
      state.isStreaming = false;
      persistChat(state);
    },
    finalizeAssistantMessage(state, action: { payload: string }) {
      const message = state.messages.find((item) => item.id === action.payload);
      if (message) message.streaming = false;
      state.isStreaming = false;
      persistChat(state);
    },
    clearConversation(state) {
      state.messages = [];
      state.sources = [];
      state.sessionId = null;
      state.error = null;
      persistChat(state);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHealth.fulfilled, (state, action: { payload: HealthResponse }) => {
        const provider = action.payload.llm_provider ?? "provider";
        const model = action.payload.llm_model ?? "model";
        const reachable = action.payload.llm_reachable ?? false;
        state.statusLabel = reachable
          ? `${provider}:${model} online · ${action.payload.chroma_documents} vectors`
          : `${provider}:${model} offline · check API key`;
      })
      .addCase(fetchHealth.rejected, (state) => {
        state.statusLabel = "API unavailable";
      })
      .addCase(ingestKnowledge.pending, (state) => {
        state.isIngesting = true;
      })
      .addCase(ingestKnowledge.fulfilled, (state, action) => {
        state.isIngesting = false;
        state.statusLabel = `Indexed ${action.payload.chunks_indexed} new chunks`;
      })
      .addCase(ingestKnowledge.rejected, (state, action) => {
        state.isIngesting = false;
        state.error = String(action.payload ?? "Failed to ingest text");
      });
  },
});

export const {
  setSessionId,
  setUseAgent,
  setSources,
  addUserMessage,
  addAssistantPlaceholder,
  appendAssistantToken,
  finalizeAssistantMessage,
  clearConversation,
  markAssistantError,
} = chatSlice.actions;

export default chatSlice.reducer;
