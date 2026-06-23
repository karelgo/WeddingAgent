"""Guest agent: dietary needs, seating, RSVP counts, plus-one resolution."""

from __future__ import annotations

from app.graph.agents._common import GROUNDING_RULE, phrase
from app.graph.state import GraphState
from app.graph.tools import rsvp


def _fallback_text(summary: dict, diets: dict, issues: list[str], seats: dict) -> str:
    lines = [
        f"RSVPs: {summary['yes']} yes, {summary['no']} no, {summary['pending']} pending "
        f"(of {summary['total_invited']} invited). Expected headcount "
        f"~{summary['attending_headcount']} incl. {summary['plus_ones_confirmed']} plus-ones.",
    ]
    if summary["pending_names"]:
        lines.append("Still to reply: " + ", ".join(summary["pending_names"]) + ".")
    if diets:
        lines.append("Dietary needs: " + "; ".join(f"{k} ({len(v)})" for k, v in diets.items()) + ".")
    if issues:
        lines.append("Plus-ones needing a name: " + ", ".join(issues) + ".")
    if seats.get("unseated_attending"):
        lines.append("Attending but unseated: " + ", ".join(seats["unseated_attending"]) + ".")
    return "\n".join(lines)


def guest_node(state: GraphState) -> GraphState:
    summary = rsvp.rsvp_summary()
    diets = rsvp.dietary_breakdown()
    issues = rsvp.plus_one_issues()
    seats = rsvp.seating()
    fallback = _fallback_text(summary, diets, issues, seats)

    prompt = (
        f"User asked: {state.get('user_input', '')}\n\n"
        f"RSVP summary: {summary}\n"
        f"Dietary needs: {diets}\n"
        f"Unresolved plus-ones: {issues}\n"
        f"Seating: {seats}\n\n"
        "Answer the user's question concretely using these figures."
    )
    text, route = phrase(
        prompt,
        pii_in_context=True,  # guest data is PII
        system="You are the couple's guest coordinator. " + GROUNDING_RULE,
        fallback=fallback,
        trace_id=state.get("trace_id"),
        name="guest-agent",
    )
    return {
        "intent": "guest",
        "result": text,
        "pii_in_context": True,
        "route_used": route,
        "agent_scratchpad": fallback,
        "retrieved_docs": [{"source": "guests.csv", "rsvp_summary": summary, "dietary": diets}],
    }
