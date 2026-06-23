"""Logistics agent: vendor status, timeline gaps, deadlines (RAG + tools)."""

from __future__ import annotations

from app.graph.agents._common import GROUNDING_RULE, phrase
from app.graph.state import GraphState
from app.graph.tools import timeline
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType


def logistics_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    res = rag_search(
        query or "vendor contract venue timeline deadlines",
        source_types=[SourceType.CONTRACT.value, SourceType.EMAIL.value, SourceType.BUDGET.value],
        k=5,
    )
    days = timeline.countdown()
    gaps = timeline.gaps()
    upcoming = gaps["upcoming_deadlines"]

    fallback_lines = [f"{days} days to go." if days >= 0 else f"The wedding was {-days} days ago."]
    if upcoming:
        fallback_lines.append("Next deadlines: " + "; ".join(f"{d['what']} ({d['due']})" for d in upcoming) + ".")
    if gaps["unpaid_vendors"]:
        fallback_lines.append(
            "Unpaid vendors: " + ", ".join(u["vendor"] for u in gaps["unpaid_vendors"]) + "."
        )
    if gaps["pending_rsvps"]["count"]:
        fallback_lines.append(f"{gaps['pending_rsvps']['count']} RSVPs still pending.")
    fallback = " ".join(fallback_lines)

    prompt = (
        f"User asked: {query}\n\n"
        f"Days to wedding: {days}\n"
        f"Open gaps: {gaps}\n\n"
        f"Relevant document snippets:\n{res.context_text() or '(none retrieved)'}\n\n"
        "Summarise vendor/timeline status and the most pressing next actions."
    )
    text, route = phrase(
        prompt,
        pii_in_context=res.pii_in_context,
        system="You are the couple's day-of logistics coordinator. " + GROUNDING_RULE,
        fallback=fallback,
        trace_id=state.get("trace_id"),
        name="logistics-agent",
    )
    return {
        "intent": "logistics",
        "result": text,
        "pii_in_context": res.pii_in_context,
        "route_used": route,
        "agent_scratchpad": fallback,
        "retrieved_docs": res.sources(),
    }
