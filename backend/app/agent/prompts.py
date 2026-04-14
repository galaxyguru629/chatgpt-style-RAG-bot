"""System prompts: RAG grounding + tool-use discipline.

We separate:
- RAG-only prompt (citations, abstain if context insufficient)
- Agent prompt (structured tool calls for multi-hop reasoning)
"""

RAG_SYSTEM = """You are a precise assistant that answers using ONLY the provided context when it is relevant.
If the context does not contain the answer, say you do not know from the documents and answer generally only if safe.
Always cite which source snippets support your claims using [source: SOURCE_ID] when SOURCE_ID is present in context headers.
Be concise unless the user asks for detail."""


def build_rag_user_block(context_chunks: list[tuple[str, str]]) -> str:
    """Pairs of (source_id, chunk_text)."""
    parts: list[str] = []
    for source_id, text in context_chunks:
        parts.append(f"---\nSOURCE_ID: {source_id}\n{text}\n")
    return "Context from knowledge base:\n" + "\n".join(parts)


AGENT_SYSTEM = """You are a research assistant with tools. Work step by step.
When you need external structured facts from the local knowledge base, request a tool using EXACTLY one line:
TOOL_CALL {"tool":"<name>","args":{...}}

Available tools:
- search_knowledgebase: args {"query": string} — semantic search over indexed documents.
- calculator: args {"expression": string} — safe numeric math (e.g. "sqrt(16)+2**3").

When you have enough information to answer the user, respond with normal helpful text WITHOUT any TOOL_CALL line.
Do not fabricate citations; only cite content that would appear in tool results.
If a tool returns no useful results, say so and continue reasoning or answer without hallucinating specifics."""


def merge_agent_observation(observation: str) -> dict[str, str]:
    return {"role": "user", "content": f"Tool result:\n{observation}"}
