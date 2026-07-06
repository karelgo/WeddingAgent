"""Shared LangGraph state for the vow copilot."""

from __future__ import annotations

from typing import Any, TypedDict


class GraphState(TypedDict, total=False):
    # Conversation so far (list of {"role","content"}). The API appends turns.
    messages: list[dict[str, str]]
    # The current user turn.
    user_input: str
    # Supervisor classification (remember | draft | refine | critique |
    # structure | deliver | inspire | balance | interview).
    intent: str
    # Retrieval results surfaced to the user (source + snippet + score).
    retrieved_docs: list[dict[str, Any]]
    # True iff any retrieved/used context is PII -> forces the local route.
    pii_in_context: bool
    # Next actions the UI can offer (e.g. open the Write screen, run de-cliché).
    suggestions: list[dict[str, str]]
    # The final answer for this turn.
    result: str
    # Which LiteLLM route actually handled the phrasing (observability/tests).
    route_used: str
    # Optional Langfuse trace correlation.
    session_id: str
    trace_id: str
