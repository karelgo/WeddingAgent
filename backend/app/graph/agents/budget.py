"""Budget agent: running totals, category breakdown, overspend flags."""

from __future__ import annotations

from app.graph.agents._common import GROUNDING_RULE, phrase
from app.graph.state import GraphState
from app.ingest.loaders import BudgetItem
from app.ingest.sample import sample_budget


def budget_summary(items: list[BudgetItem] | None = None) -> dict:
    items = items if items is not None else sample_budget()
    by_category: dict[str, dict[str, float]] = {}
    for it in items:
        cat = by_category.setdefault(it.category, {"estimated": 0.0, "actual": 0.0})
        cat["estimated"] += it.estimated
        cat["actual"] += it.actual

    total_est = sum(it.estimated for it in items)
    total_act = sum(it.actual for it in items)
    overspend = [
        {"item": it.item, "over_by": round(it.actual - it.estimated, 2), "vendor": it.vendor}
        for it in items
        if it.actual > it.estimated
    ]
    outstanding = round(sum(it.actual for it in items if not it.paid), 2)
    return {
        "total_estimated": round(total_est, 2),
        "total_actual": round(total_act, 2),
        "delta_vs_estimate": round(total_act - total_est, 2),
        "outstanding_unpaid": outstanding,
        "by_category": {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in by_category.items()},
        "overspend_items": overspend,
    }


def _fallback_text(s: dict) -> str:
    lines = [
        f"Budget: actual {s['total_actual']:.0f} vs estimated {s['total_estimated']:.0f} "
        f"(delta {s['delta_vs_estimate']:+.0f}). Outstanding unpaid: {s['outstanding_unpaid']:.0f}.",
        "By category:",
    ]
    for cat, v in s["by_category"].items():
        flag = "  ⚠ over" if v["actual"] > v["estimated"] else ""
        lines.append(f"  - {cat}: {v['actual']:.0f} / {v['estimated']:.0f}{flag}")
    if s["overspend_items"]:
        lines.append("Overspends:")
        for o in s["overspend_items"]:
            lines.append(f"  - {o['item']}: +{o['over_by']:.0f}")
    return "\n".join(lines)


def budget_node(state: GraphState) -> GraphState:
    summary = budget_summary()
    fallback = _fallback_text(summary)
    prompt = (
        f"User asked: {state.get('user_input', '')}\n\n"
        f"Budget figures (EUR):\n{summary}\n\n"
        "Give a short, clear answer: where we stand vs estimate, any overspends, "
        "and what's still unpaid."
    )
    text, route = phrase(
        prompt,
        pii_in_context=True,  # budget figures are PII
        system="You are the couple's budget analyst. " + GROUNDING_RULE,
        fallback=fallback,
        trace_id=state.get("trace_id"),
        name="budget-agent",
    )
    return {
        "intent": "budget",
        "result": text,
        "pii_in_context": True,
        "route_used": route,
        "agent_scratchpad": fallback,
        "retrieved_docs": [{"source": "budget.csv", "summary": summary}],
    }
