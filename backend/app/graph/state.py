"""Shared LangGraph state."""

from __future__ import annotations

from typing import Any, TypedDict


class GraphState(TypedDict, total=False):
    # Conversation so far (list of {"role","content"}). The API appends turns.
    messages: list[dict[str, str]]
    # The current user turn.
    user_input: str
    # Supervisor classification: logistics | budget | guest | surprise.
    intent: str
    # Retrieval results surfaced to the user (source + snippet + score).
    retrieved_docs: list[dict[str, Any]]
    # True iff any retrieved/used context is PII -> forces the local route.
    pii_in_context: bool
    # Free-form working notes the agent computed (tool outputs, etc.).
    agent_scratchpad: str
    # The final answer for this turn.
    result: str
    # Which LiteLLM route actually handled the phrasing (observability/tests).
    route_used: str
    # Optional Langfuse trace correlation.
    session_id: str
    trace_id: str
