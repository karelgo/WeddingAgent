"""The vow copilot supervisor: classify intent, route to a specialist node.

Classification is deterministic keyword scoring (works fully offline); the local
model is only a tie-breaker when nothing matches. Each turn is one Langfuse trace
tree: supervise -> specialist -> (tool/LLM).
"""

from __future__ import annotations

import logging
from functools import lru_cache

from app.graph.agents.nodes import NODES
from app.graph.state import GraphState
from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.observability.langfuse_cb import flush as _langfuse_flush
from app.observability.langfuse_cb import start_trace

logger = logging.getLogger("vows.supervisor")

INTENTS = tuple(NODES.keys())  # remember, draft, refine, critique, structure, deliver, inspire, balance, interview

# Tie order favours the more specific / action intents over generic ones.
_PRIORITY = ["interview", "balance", "deliver", "critique", "refine", "structure", "inspire", "draft", "remember"]

_KEYWORDS: dict[str, list[str]] = {
    "remember": [
        "remember", "memory", "memories", "moment", "moments", "how we met", "our story",
        "proposal", "first date", "recall", "surface", "find", "material", "what should i say about",
    ],
    "draft": [
        "draft", "write", "start", "help me write", "compose", "first version", "generate", "blank page",
    ],
    "refine": [
        "refine", "de-cliche", "decliche", "cliche", "cliché", "humanize", "humanise", "sound like me",
        "too generic", "edit", "rewrite", "polish", "make it better",
    ],
    "critique": [
        "critique", "feedback", "review", "is this good", "what do you think", "score", "improve",
        "too long", "too short", "honest opinion",
    ],
    "structure": [
        "structure", "outline", "template", "shape", "format", "order", "sections", "how do i organize",
    ],
    "deliver": [
        "deliver", "read", "read aloud", "say", "practice", "rehearse", "nervous", "teleprompter",
        "how long", "reading time", "breathe", "pace", "out loud",
    ],
    "inspire": [
        "inspire", "inspiration", "example", "examples", "tradition", "traditional", "quote", "quotes",
        "religious", "secular", "vow ideas", "ideas", "reading",
    ],
    "balance": [
        "balance", "match", "matching", "partner", "same length", "fair", "coordinate", "compare vows",
        "in sync", "harmony",
    ],
    "interview": [
        "interview", "questions", "ask me", "prompt me", "don't know where to start",
        "help me think", "guide me", "where do i start",
    ],
}


def _score(text: str) -> dict[str, int]:
    t = text.lower()
    return {intent: sum(t.count(kw) for kw in kws) for intent, kws in _KEYWORDS.items()}


def classify_intent(text: str, *, use_llm: bool = True) -> str:
    scores = _score(text)
    best = max(scores.values()) if scores else 0
    if best > 0:
        return min((i for i in INTENTS if scores[i] == best), key=_PRIORITY.index)
    if use_llm:
        llm = _classify_with_llm(text)
        if llm in INTENTS:
            return llm
    return "remember"  # a good, safe default: surface material to start from


def _classify_with_llm(text: str) -> str | None:
    """Single-word classification via the local route. NON-PII (the question text
    only). Returns None on any failure so callers fall back deterministically."""
    try:
        resp = gateway.complete(
            f"Classify this wedding-vow request into exactly one of "
            f"{', '.join(INTENTS)}.\n\nRequest: {text}\n\nReply with one word.",
            tag=PIITag.NON_PII,
            route=LOCAL_PII_ROUTE,
            system="You are an intent router for a vow-writing app. Reply with exactly one word.",
            temperature=0.0,
            max_tokens=4,
        )
        word = resp.text.strip().lower().split()[0] if resp.text.strip() else ""
        return word if word in INTENTS else None
    except Exception:  # noqa: BLE001
        return None


def supervise_node(state: GraphState) -> GraphState:
    return {"intent": classify_intent(state.get("user_input", ""))}


def _route_by_intent(state: GraphState) -> str:
    return state.get("intent", "remember")


@lru_cache
def get_graph():
    from langgraph.graph import END, START, StateGraph

    g = StateGraph(GraphState)
    g.add_node("supervise", supervise_node)
    for name, fn in NODES.items():
        g.add_node(name, fn)

    g.add_edge(START, "supervise")
    g.add_conditional_edges("supervise", _route_by_intent, {name: name for name in NODES})
    for name in NODES:
        g.add_edge(name, END)
    return g.compile()


def run_turn(
    user_input: str,
    *,
    messages: list[dict[str, str]] | None = None,
    session_id: str | None = None,
    trace_id: str | None = None,
) -> GraphState:
    """Run one copilot turn through the compiled graph as ONE Langfuse trace."""
    handler = None
    if trace_id is None:
        trace_id, handler = start_trace(
            name="vow-copilot-turn", session_id=session_id, input=user_input, tags=["copilot"]
        )
    state: GraphState = {
        "user_input": user_input,
        "messages": messages or [],
        "session_id": session_id or "",
        "trace_id": trace_id,
    }
    config: dict = {}
    if handler is not None:
        config["callbacks"] = [handler]
    try:
        return get_graph().invoke(state, config=config or None)
    finally:
        _langfuse_flush()
