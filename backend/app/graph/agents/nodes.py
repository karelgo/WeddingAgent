"""Vow-copilot specialist nodes.

Each node is a thin agent: it does a little real work inline (grounded in the
couple's own memories, on the LOCAL route) and points the user to the dedicated
screen for the heavy lifting. Everything degrades gracefully offline via the
deterministic fallbacks in the underlying modules.
"""

from __future__ import annotations

from app.graph.agents._common import phrase
from app.graph.state import GraphState
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType
from app.modules import critique as critique_mod
from app.modules import delivery as delivery_mod
from app.modules import interview as interview_mod
from app.modules import library as library_mod
from app.modules import vows as vows_mod

_MEMORY_SOURCES = [
    SourceType.MILESTONE.value, SourceType.MEMORY.value, SourceType.CAPTION.value,
    SourceType.CHAT.value, SourceType.LETTER.value, SourceType.INTERVIEW.value,
]


def _looks_like_draft(text: str) -> bool:
    """Heuristic: did the user paste an actual draft to work on?"""
    return len(text.split()) >= 25 or text.count("\n") >= 2


def _suggest(action: str, label: str, screen: str) -> dict[str, str]:
    return {"action": action, "label": label, "screen": screen}


def _base(intent: str, result: str, route: str, *, pii: bool = True,
          suggestions: list[dict] | None = None, docs: list[dict] | None = None) -> GraphState:
    return {
        "intent": intent,
        "result": result,
        "route_used": route,
        "pii_in_context": pii,
        "suggestions": suggestions or [],
        "retrieved_docs": docs or [],
    }


# ---------------------------------------------------------------------------
def remember_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    res = rag_search(query or "how we met proposal inside jokes promise", source_types=_MEMORY_SOURCES, k=5)
    moments = "\n".join(f"• {c.text[:120]}" for c in res.chunks) or "(add some memories first)"
    prompt = (
        f"The user is looking for material for their vows. They said: {query}\n\n"
        f"Grounded moments from their own memories:\n{res.context_text()}\n\n"
        "In 2-3 sentences, reflect back the 2 most vivid, specific moments and invite "
        "them to pick a few on the Write screen. Do NOT write vows here."
    )
    text, route = phrase(
        prompt, pii_in_context=res.pii_in_context or True,
        system="You are a warm vow companion. Be brief, specific, encouraging.",
        fallback=f"Here are a few real moments to build from:\n{moments}\n\nOpen the Write screen to pick the ones that matter and start drafting.",
        trace_id=state.get("trace_id"), name="copilot-remember",
    )
    return _base("remember", text, route, suggestions=[_suggest("open", "Pick moments & write", "write")], docs=res.sources())


def draft_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    res = rag_search(query or "how we met proposal promise", source_types=_MEMORY_SOURCES, k=4)
    picked = [c.text for c in res.chunks][:3]
    out = vows_mod.draft_vows(moments=picked, tone=0.5, words=120, trace_id=state.get("trace_id"))
    starter = out["variants"][0] if out["variants"] else "(add some memories, then I can draft a starting point)"
    result = (
        "Here's a rough starting point, grounded only in your real moments — treat it as "
        "clay, not a finished vow:\n\n" + starter
    )
    return _base("draft", result, "local-pii",
                 suggestions=[_suggest("open", "Refine on the Write screen", "write")], docs=res.sources())


def refine_node(state: GraphState) -> GraphState:
    text = state.get("user_input", "")
    if _looks_like_draft(text):
        out = vows_mod.humanize(text, trace_id=state.get("trace_id"))
        best = out["variants"][0] if out["variants"] else text
        result = "Here it is with the clichés and hedging stripped back — keep what sounds like you:\n\n" + best
        return _base("refine", result, "local-pii",
                     suggestions=[_suggest("open", "Keep editing", "write")])
    return _base(
        "refine",
        "Paste your draft here (or open the Write screen) and I'll strip the clichés and hedging "
        "while keeping your voice. The de-cliché pass never adds facts.",
        "local-pii", suggestions=[_suggest("open", "Open the Write screen", "write")],
    )


def critique_node(state: GraphState) -> GraphState:
    text = state.get("user_input", "")
    if _looks_like_draft(text):
        c = critique_mod.critique(text, trace_id=state.get("trace_id"))
        strengths = " ".join(c["strengths"][:2])
        suggestions = " ".join(f"• {s}" for s in c["suggestions"][:3])
        result = (
            f"Overall it scores {c['overall']}/100. {strengths}\n\n"
            f"To make it land harder:\n{suggestions}\n\n{c['coaching']}"
        )
        return _base("critique", result, "local-pii",
                     suggestions=[_suggest("open", "See the full critique", "write")])
    return _base(
        "critique",
        "Share your draft and I'll score it for specificity, freshness, promises, and length — "
        "and point at the exact lines to sharpen. I coach; I won't rewrite it for you.",
        "local-pii", suggestions=[_suggest("open", "Open the Write screen", "write")],
    )


def structure_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    res = rag_search(query or "how we met promise future", source_types=_MEMORY_SOURCES, k=4)
    out = vows_mod.outline(moments=[c.text for c in res.chunks][:4], trace_id=state.get("trace_id"))
    lines = "\n".join(f"{i+1}. {s['title']} — {s['guidance']}" for i, s in enumerate(out["sections"]))
    result = "A shape to hang your vows on:\n\n" + lines + "\n\nBrowse full templates on the Inspire screen."
    return _base("structure", result, "local-pii",
                 suggestions=[_suggest("open", "Browse templates", "inspire"),
                              _suggest("open", "Start writing", "write")], docs=res.sources())


def deliver_node(state: GraphState) -> GraphState:
    text = state.get("user_input", "")
    if _looks_like_draft(text):
        plan = delivery_mod.rehearsal(text)
        tips = "\n".join(f"• {t}" for t in plan["tips"][:3])
        result = (
            f"Spoken, this runs about {plan['stats']['reading_time']}. "
            f"Practice notes:\n{tips}\n\nOpen the Deliver screen for breath marks and teleprompter mode."
        )
        return _base("deliver", result, "local-pii", pii=True,
                     suggestions=[_suggest("open", "Open the teleprompter", "deliver")])
    return _base(
        "deliver",
        "When you've got a draft, I'll estimate the reading time, mark where to breathe, flag the "
        "emotional beats, and give you a phone teleprompter. Paste it here or open the Deliver screen.",
        "local-pii", pii=False, suggestions=[_suggest("open", "Open the Deliver screen", "deliver")],
    )


def inspire_node(state: GraphState) -> GraphState:
    query = state.get("user_input", "")
    hits = library_mod.search(query)
    trads = hits["traditions"] or library_mod.list_traditions()[:3]
    qs = hits["quotes"] or library_mod.quotes()[:2]
    trad_line = "; ".join(f"{t['name']}" for t in trads[:3])
    quote_line = (f"\n\nA line you could weave in: “{qs[0]['text']}” — {qs[0]['author']}" if qs else "")
    result = (
        f"Traditions worth a look: {trad_line}.{quote_line}\n\n"
        "The Inspire screen has structures, examples, and quotes from many traditions."
    )
    return _base("inspire", result, "local-pii", pii=False,
                 suggestions=[_suggest("open", "Open the inspiration library", "inspire")])


def balance_node(state: GraphState) -> GraphState:
    result = (
        "Want your vows to match your partner's without spoiling the surprise? The Balance screen "
        "compares length, reading time, and number of promises, and flags any lines you've "
        "accidentally both written — all without showing either of you the other's words."
    )
    return _base("balance", result, "local-pii", pii=False,
                 suggestions=[_suggest("open", "Open the Balance check", "balance")])


def interview_node(state: GraphState) -> GraphState:
    q = interview_mod.starter_questions(1)[0]
    result = (
        "Let's find the real material. Here's a first question:\n\n"
        f"“{q['question']}”\n\nThe Interview screen walks you through the rest, one question at a "
        "time, and turns your answers into moments you can build from."
    )
    return _base("interview", result, "local-pii", pii=False,
                 suggestions=[_suggest("open", "Start the interview", "interview")])


NODES = {
    "remember": remember_node,
    "draft": draft_node,
    "refine": refine_node,
    "critique": critique_node,
    "structure": structure_node,
    "deliver": deliver_node,
    "inspire": inspire_node,
    "balance": balance_node,
    "interview": interview_node,
}
