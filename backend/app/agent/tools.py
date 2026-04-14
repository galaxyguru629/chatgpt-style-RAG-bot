"""Agent tools: retrieval, safe math, optional HTTP GET.

HTTP is disabled by default to reduce SSRF risk; enable with AGENT_ENABLE_HTTP_TOOL=true in env.
"""

from __future__ import annotations

import ast
import json
import logging
import math
import operator
import re
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.rag.retriever import retrieve
from app.rag.vector_store import RetrievedChunk

_log = logging.getLogger(__name__)

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_ALLOWED_FUNCS = {
    "sqrt": math.sqrt,
    "log": math.log,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "pi": lambda: math.pi,
    "e": lambda: math.e,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return float(_ALLOWED_BINOPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right)))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return float(_ALLOWED_UNARY[type(node.op)](_safe_eval(node.operand)))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id
        if fn not in _ALLOWED_FUNCS:
            raise ValueError("Function not allowed")
        args = [_safe_eval(a) for a in node.args]
        return float(_ALLOWED_FUNCS[fn](*args))
    if isinstance(node, ast.Name) and node.id in _ALLOWED_FUNCS:
        return float(_ALLOWED_FUNCS[node.id]())
    raise ValueError("Unsupported expression")


def tool_calculator(expression: str) -> str:
    expr = expression.strip()
    if not expr:
        return "Empty expression"
    try:
        tree = ast.parse(expr, mode="eval")
        val = _safe_eval(tree)
        return str(val)
    except Exception as e:
        return f"Could not evaluate: {e}"


def tool_search_knowledgebase(query: str, top_k: int | None = None) -> tuple[str, list[RetrievedChunk]]:
    chunks = retrieve(query, top_k=top_k)
    if not chunks:
        return "No matching documents found.", []
    lines: list[str] = []
    for c in chunks:
        sid = str(c.metadata.get("source_id", c.id))
        dist = f"{c.distance:.4f}" if c.distance is not None else "n/a"
        lines.append(f"[{sid}] (distance={dist})\n{c.text}")
    return "\n\n".join(lines), chunks


_TOOL_CALL_RE = re.compile(r"TOOL_CALL\s*(\{.*\})\s*", re.DOTALL)


def parse_tool_call(text: str) -> dict[str, Any] | None:
    m = _TOOL_CALL_RE.search(text.strip())
    if not m:
        return None
    try:
        obj = json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict):
        return None
    if obj.get("tool") not in {"search_knowledgebase", "calculator", "http_get"}:
        return None
    return obj


async def dispatch_tool(
    call: dict[str, Any],
    default_top_k: int | None,
) -> tuple[str, list[RetrievedChunk]]:
    name = call.get("tool")
    args = call.get("args") or {}
    if name == "search_knowledgebase":
        q = str(args.get("query", "")).strip()
        if not q:
            return "Missing query for search_knowledgebase.", []
        return tool_search_knowledgebase(q, top_k=default_top_k)
    if name == "calculator":
        return tool_calculator(str(args.get("expression", ""))), []
    if name == "http_get":
        if not settings.agent_enable_http_tool:
            return "http_get tool is disabled by server configuration.", []
        url = str(args.get("url", "")).strip()
        return await _safe_http_get(url), []
    return f"Unknown tool: {name}", []


async def _safe_http_get(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return "Invalid URL"
    host = parsed.hostname or ""
    if host in {"localhost", "127.0.0.1", "::1"} or host.startswith("192.168.") or host.startswith("10."):
        return "Blocked URL (private network)"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.get(url, headers={"User-Agent": "RAG-Agent/1.0"})
            text = r.text[:8000]
            return f"Status {r.status_code}\n{text}"
    except Exception as e:
        return f"HTTP error: {e}"
