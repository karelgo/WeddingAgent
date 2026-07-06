"""Vow writing — draft, outline, humanize, translate. Private, local-only.

The point is not to write the vows *for* you. It is to help you remember the
real moments and say them in your own voice. Everything biases toward concrete
specifics, the couple's own language, and short honest sentences over florid
ones.

PII routing:
  - Moment surfacing, drafting, outlining, translating, and the anti-"AI voice"
    rewrite all handle the couple's real content -> LOCAL route (fail-closed).
  - Only the *generic* style rules (ANTI_AI_VOICE_RULES) contain no personal
    data; `refine_style_guide()` shows the NON_PII cloud path.
"""

from __future__ import annotations

import re

from app.graph.agents._common import phrase
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType
from app.llm import gateway
from app.llm.tags import CLOUD_CREATIVE_ROUTE, LOCAL_PII_ROUTE, PIITag
from app.modules.analysis import CLICHES, HEDGES, find_cliches, score_tone  # re-exported
from app.observability.langfuse_cb import litellm_metadata

__all__ = [
    "ANTI_AI_VOICE_RULES", "CLICHES", "find_cliches", "score_tone",
    "surface_moments", "draft_vows", "humanize", "outline", "translate",
    "refine_style_guide",
]

# Memory sources vows are grounded in (never contracts/budgets — this is a vow app).
_CORPUS = [
    SourceType.MILESTONE.value, SourceType.MEMORY.value, SourceType.CAPTION.value,
    SourceType.CHAT.value, SourceType.LETTER.value, SourceType.INTERVIEW.value,
]

# Generic, contains NO personal data — safe for the NON_PII path.
ANTI_AI_VOICE_RULES = (
    "Make this sound like a real person, not a greeting card:\n"
    "- Cut wedding clichés (best friend, my everything, soulmate, happily ever after,"
    " two become one, written in the stars, complete me).\n"
    "- Remove hedging ('I just', 'I really', 'I think', 'sort of').\n"
    "- Vary sentence length; let some sentences be very short.\n"
    "- Keep the author's own words, in-jokes and specific details. Never add facts.\n"
    "- Concrete over abstract. Plain over florid."
)


# ---------------------------------------------------------------------------
# 1. Moment surfacing — grounded retrieval, nothing invented. LOCAL.
# ---------------------------------------------------------------------------
def surface_moments(query: str, *, k: int = 8) -> dict:
    res = rag_search(query or "first date trip proposal inside jokes favourite promise", source_types=_CORPUS, k=k)
    moments = [
        {"text": c.text, "source": c.source, "source_type": c.source_type, "score": s}
        for c, s in zip(res.chunks, res.scores)
    ]
    return {"moments": moments, "pii_in_context": res.pii_in_context or bool(moments)}


# ---------------------------------------------------------------------------
# 2. Draft assistance — variants from the user's picked moments. LOCAL.
# ---------------------------------------------------------------------------
def _tone_label(tone: float) -> str:
    if tone < 0.34:
        return "playful"
    if tone < 0.67:
        return "warm"
    return "solemn"


def draft_vows(
    *,
    moments: list[str],
    tone: float = 0.5,
    words: int = 180,
    kind: str = "vows",
    structure: list[str] | None = None,
    to_name: str = "",
    trace_id: str | None = None,
) -> dict:
    label = _tone_label(tone)
    picked = "\n".join(f"- {m}" for m in moments) or "(none selected)"
    target = "personal letter" if kind == "letter" else "set of wedding vows"
    addressee = f" addressed to {to_name}" if to_name else ""
    struct_line = (
        f"Follow this shape: {', '.join(structure)}.\n" if structure else ""
    )
    prompt = (
        f"Help draft a {target}{addressee}, ~{words} words, in a {label} tone. Use ONLY these "
        f"real moments the author chose:\n{picked}\n\n{struct_line}{ANTI_AI_VOICE_RULES}\n\n"
        "Offer 3 distinct variants. Separate each variant with a line containing only '---'."
    )
    fallback = "\n---\n".join(_fallback_drafts(moments, label, kind))
    text, _route = phrase(
        prompt,
        pii_in_context=True,  # real personal content -> local route
        system="You help someone find their own words. You never invent details.",
        fallback=fallback,
        trace_id=trace_id,
        name="vow-draft",
        temperature=0.6,
        max_tokens=900,
    )
    return {"tone": label, "words": words, "kind": kind, "variants": _split_variants(text)}


def _fallback_drafts(moments: list[str], label: str, kind: str) -> list[str]:
    if not moments:
        return ["(Pick a few moments and I'll help you start.)"]
    bits = [re.sub(r"\s+", " ", m).strip().rstrip(".") for m in moments[:4]]
    opener = {
        "playful": "Okay, the honest version:",
        "warm": "Here's what I keep coming back to.",
        "solemn": "I want to begin with what is true.",
    }[label]
    body = ". ".join(bits) + "."
    v1 = f"{opener} {body} That's the person I'm choosing, on purpose, today."
    v2 = f"{body} I'm not going to dress it up. I just want more of it, with you."
    return [v1, v2]


# ---------------------------------------------------------------------------
# 3. Outline — a structure scaffold from the chosen moments. LOCAL.
# ---------------------------------------------------------------------------
def outline(*, moments: list[str], tone: float = 0.5, kind: str = "vows", trace_id: str | None = None) -> dict:
    label = _tone_label(tone)
    picked = "\n".join(f"- {m}" for m in moments) or "(none selected)"
    prompt = (
        f"Propose a section-by-section OUTLINE (not full prose) for a {label} {kind}. "
        f"For each section give a short title and one line on what to put there, drawn "
        f"from these real moments:\n{picked}\n\n"
        "Return 4-6 sections, each as 'Title — what goes here'. One per line."
    )
    fallback = "\n".join(f"{t} — {g}" for t, g in _fallback_outline(kind))
    text, _route = phrase(
        prompt,
        pii_in_context=True,
        system="You are a structure coach. Outlines only, never full vows.",
        fallback=fallback,
        trace_id=trace_id,
        name="vow-outline",
        temperature=0.4,
        max_tokens=400,
    )
    return {"sections": _parse_outline(text) or [{"title": t, "guidance": g} for t, g in _fallback_outline(kind)]}


def _fallback_outline(kind: str) -> list[tuple[str, str]]:
    if kind == "letter":
        return [
            ("Open with a small, true image", "A concrete moment, mid-scene."),
            ("Who you are to me", "One specific way they changed your everyday life."),
            ("A hard time we got through", "Proof, not a slogan."),
            ("What I'm promising", "2-3 concrete, keepable promises."),
            ("Close", "Short. Land it plainly."),
        ]
    return [
        ("Open with a specific moment", "Drop us into a real scene, not a definition of love."),
        ("Who you are", "One or two concrete details only you would know."),
        ("What we've been through", "A hard day you were steady on."),
        ("My promises", "3 specific promises — small and keepable beats grand."),
        ("Close", "One short line. Say it, don't perform it."),
    ]


def _parse_outline(text: str) -> list[dict]:
    out: list[dict] = []
    for line in (text or "").splitlines():
        line = re.sub(r"^\s*[-*\d.)]+\s*", "", line).strip()
        if not line:
            continue
        parts = re.split(r"\s[—:-]\s", line, maxsplit=1)
        title = parts[0].strip()
        guidance = parts[1].strip() if len(parts) > 1 else ""
        if title:
            out.append({"title": title, "guidance": guidance})
    return out[:6]


# ---------------------------------------------------------------------------
# 4. Anti-"AI voice" pass on REAL content -> LOCAL. (Generic rules are NON_PII.)
# ---------------------------------------------------------------------------
def humanize(text: str, *, trace_id: str | None = None) -> dict:
    prompt = f"{ANTI_AI_VOICE_RULES}\n\nRewrite this, keeping the author's voice. Give 3 variants separated by a line with only '---':\n\n{text}"
    fallback = "\n---\n".join(_decliche_variants(text))
    out, _route = phrase(
        prompt,
        pii_in_context=True,  # the actual draft is personal -> local
        system="You strip cliché and restore a human voice without adding facts.",
        fallback=fallback,
        trace_id=trace_id,
        name="vow-humanize",
        temperature=0.5,
        max_tokens=900,
    )
    return {"variants": _split_variants(out)}


# ---------------------------------------------------------------------------
# 5. Translate a finished draft into another language. LOCAL (real content).
# ---------------------------------------------------------------------------
def translate(text: str, *, language: str, trace_id: str | None = None) -> dict:
    prompt = (
        f"Translate these wedding vows into {language}. Preserve the voice, the short "
        f"sentences, and every specific detail. Do not add or remove content, and do "
        f"not smooth it into clichés:\n\n{text}"
    )
    out, _route = phrase(
        prompt,
        pii_in_context=True,
        system="You are a literary translator who keeps a personal voice intact.",
        fallback=text,  # offline: return the original unchanged
        trace_id=trace_id,
        name="vow-translate",
        temperature=0.3,
        max_tokens=900,
    )
    return {"language": language, "text": out}


def refine_style_guide(extra: str = "") -> str:
    """Demonstrates the NON_PII path: the generic rules contain no personal data,
    so they may be improved on the cloud-creative route. Never pass real content
    here. Falls back to the static rules offline."""
    text, _route = _maybe_cloud(
        f"Improve these generic editing rules for de-cliché-ing wedding vows. "
        f"Keep them generic (NO personal data).\n\n{ANTI_AI_VOICE_RULES}\n{extra}"
    )
    return text or ANTI_AI_VOICE_RULES


def _maybe_cloud(prompt: str) -> tuple[str, str]:
    """Try the NON_PII cloud-creative route; fall back to local; then to ''."""
    for route in (CLOUD_CREATIVE_ROUTE, LOCAL_PII_ROUTE):
        try:
            resp = gateway.complete(
                prompt, tag=PIITag.NON_PII, route=route, temperature=0.4, max_tokens=400,
                metadata=litellm_metadata(name="style-guide-refine"),
            )
            if resp.text.strip():
                return resp.text.strip(), route
        except Exception:  # noqa: BLE001
            continue
    return "", ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _split_variants(text: str) -> list[str]:
    if not text:
        return []
    parts = re.split(r"^\s*-{3,}\s*$", text.strip(), flags=re.MULTILINE)
    variants = [re.sub(r"^\s*(variant\s*\d+[:.)]?\s*)", "", p.strip(), flags=re.IGNORECASE) for p in parts]
    return [v for v in variants if v][:3] or [text.strip()]


def _decliche_variants(text: str) -> list[str]:
    cleaned = text
    for c in CLICHES:
        cleaned = re.sub(re.escape(c), "", cleaned, flags=re.IGNORECASE)
    for h in HEDGES:
        cleaned = re.sub(h, " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip().strip(",.")
    short = ". ".join(s.strip() for s in re.split(r"[.!?]", cleaned) if s.strip())
    return [cleaned or text, short or text]
