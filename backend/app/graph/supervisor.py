"""The supervisor: classify intent, route to a specialist, return the turn.

Multi-turn follow-ups are handled by re-invoking the graph with accumulated
messages (the API loop), keeping each turn a clean supervise -> specialist pass.
"""

from __future__ import annotations

import logging
from functools import lru_cache

from app.graph.agents.budget import budget_node
from app.graph.agents.guest import guest_node
from app.graph.agents.logistics import logistics_node
from app.graph.agents.surprise import surprise_node
from app.graph.state import GraphState
from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.observability.langfuse_cb import flush as _langfuse_flush
from app.observability.langfuse_cb import start_trace

logger = logging.getLogger("wedding.supervisor")

INTENTS = ("logistics", "budget", "guest", "surprise")

# Keyword scoring is deterministic (works offline). The LLM is only a tie-breaker
# when no keywords match. Tie order favours the more specific intents.
_PRIORITY = ["surprise", "guest", "budget", "logistics"]
_KEYWORDS: dict[str, list[str]] = {
    "budget": [
        "budget", "cost", "spend", "spent", "overspend", "over budget", "payment",
        "paid", "unpaid", "deposit", "balance", "money", "price", "invoice", "eur",
    ],
    "guest": [
        "guest", "rsvp", "dietary", "diet", "allerg", "vegan", "vegetarian", "seat",
        "seating", "table", "plus one", "plus-one", "headcount", "attending",
        "who's coming", "who is coming",
    ],
    "surprise": [
        "vow", "vows", "story of us", "quiz", "reveal", "narrative", "letter",
        "speech", "surprise", "story",
    ],
    "logistics": [
        "vendor", "contract", "venue", "timeline", "schedule", "deadline", "due",
        "photographer", "band", "music", "flowers", "florist", "shuttle", "caterer",
        "catering", "coordinator", "day-of", "day of", "gap", "run sheet",
    ],
}


def _score(text: str) -> dict[str, int]:
    t = text.lower()
    return {intent: sum(t.count(kw) for kw in kws) for intent, kws in _KEYWORDS.items()}


def classify_intent(text: str, *, use_llm: bool = True) -> str:
    scores = _score(text)
    best = max(scores.values()) if scores else 0
    if best > 0:
        # Highest score; ties broken by specificity priority.
        return min((i for i in INTENTS if scores[i] == best), key=_PRIORITY.index)
    if use_llm:
        llm = _classify_with_llm(text)
        if llm in INTENTS:
            return llm
    return "logistics"


def _classify_with_llm(text: str) -> str | None:
    """Single-word classification via the local route. NON-PII (the question text
    only). Returns None on any failure so callers fall back deterministically."""
    try:
        resp = gateway.complete(
            f"Classify this wedding-planning request into exactly one of "
            f"{', '.join(INTENTS)}.\n\nRequest: {text}\n\nReply with one word.",
            tag=PIITag.NON_PII,
            route=LOCAL_PII_ROUTE,
            system="You are an intent router. Reply with exactly one word.",
            temperature=0.0,
            max_tokens=4,
        )
        word = resp.text.strip().lower().split()[0] if resp.text.strip() else ""
        return word if word in INTENTS else None
    except Exception:  # noqa: BLE001
        return None


def supervise_node(state: GraphState) -> GraphState:
    intent = classify_intent(state.get("user_input", ""))
    return {"intent": intent}


def _route_by_intent(state: GraphState) -> str:
    return state.get("intent", "logistics")


@lru_cache
def get_graph():
    from langgraph.graph import END, START, StateGraph

    g = StateGraph(GraphState)
    g.add_node("supervise", supervise_node)
    g.add_node("logistics", logistics_node)
    g.add_node("budget", budget_node)
    g.add_node("guest", guest_node)
    g.add_node("surprise", surprise_node)

    g.add_edge(START, "supervise")
    g.add_conditional_edges(
        "supervise",
        _route_by_intent,
        {"logistics": "logistics", "budget": "budget", "guest": "guest", "surprise": "surprise"},
    )
    for node in ("logistics", "budget", "guest", "surprise"):
        g.add_edge(node, END)
    return g.compile()


def run_turn(
    user_input: str,
    *,
    messages: list[dict[str, str]] | None = None,
    session_id: str | None = None,
    trace_id: str | None = None,
) -> GraphState:
    """Run one concierge turn through the compiled graph as ONE Langfuse trace.

    A single trace is opened for the turn; its LangChain handler captures the
    graph-node spans and the same trace_id is threaded (via litellm_metadata in
    each agent) into the LLM generations, so the whole turn is one trace tree:
    supervise -> agent -> tool -> LLM.
    """
    handler = None
    if trace_id is None:
        trace_id, handler = start_trace(
            name="concierge-turn", session_id=session_id, input=user_input, tags=["concierge"]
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
