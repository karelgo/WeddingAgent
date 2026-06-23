"""Surprise agent: routes 'Story of Us' vs 'Vow Assistant' requests.

In chat, this agent grounds a short, helpful pointer (and surfaces a couple of
real moments) and tells the user which dedicated surface to open. The full
generation lives in modules/story_of_us.py and modules/vows.py, reached via the
/story and /vows APIs. Relationship corpus is PII -> local route.
"""

from __future__ import annotations

from app.graph.agents._common import phrase
from app.graph.state import GraphState
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType

_VOW_WORDS = ("vow", "vows", "letter", "speech", "what to say", "write to")
_STORY_WORDS = ("story of us", "story", "quiz", "reveal", "narrative", "chapters")


def classify_surprise(text: str) -> str:
    t = text.lower()
    if any(w in t for w in _VOW_WORDS):
        return "vows"
    if any(w in t for w in _STORY_WORDS):
        return "story"
    return "story"


def surprise_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    kind = classify_surprise(query)
    res = rag_search(
        query or "first date proposal rainy hike inside jokes",
        source_types=[SourceType.MILESTONE.value, SourceType.CAPTION.value, SourceType.CHAT.value],
        k=4,
    )
    moments = "; ".join(c.text[:80] for c in res.chunks) or "(seed the relationship corpus first)"

    if kind == "vows":
        fallback = (
            "Open the private Vow Assistant (/vows). I'll surface specific, grounded "
            f"moments and help you draft in your own voice. A few I see now: {moments}"
        )
    else:
        fallback = (
            "Open Story of Us (/story) to draft the chaptered narrative + guest quiz "
            f"(human-edited before anyone sees it). Moments I can build from: {moments}"
        )

    prompt = (
        f"User asked: {query}\n\nGrounded moments:\n{res.context_text()}\n\n"
        f"In 2-3 sentences, point them to the {'Vow Assistant' if kind == 'vows' else 'Story of Us'} "
        "surface and mention one concrete moment. Do not write the vows/story here."
    )
    text, route = phrase(
        prompt,
        pii_in_context=res.pii_in_context or True,  # relationship corpus is PII
        system="You are a warm, discreet wedding concierge. Be brief and specific.",
        fallback=fallback,
        trace_id=state.get("trace_id"),
        name="surprise-agent",
    )
    return {
        "intent": "surprise",
        "result": text,
        "pii_in_context": True,
        "route_used": route,
        "agent_scratchpad": f"kind={kind}",
        "retrieved_docs": res.sources(),
    }
