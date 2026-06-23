"""Vow Assistant — private. The most sensitive surface.

The point is not to write the vows. It is to help the user *remember* and say it
in their own voice. Bias everything toward concrete specifics, the couple's own
language, and short honest sentences over florid ones.

PII routing:
  - Moment surfacing + drafting handle the couple's real content -> LOCAL route.
  - The anti-"AI voice" rewrite of REAL content also stays LOCAL.
  - Only the *generic* style rules (ANTI_AI_VOICE_RULES) contain no personal
    data; `refine_style_guide()` shows the NON_PII path. The user-facing
    `humanize()` always operates on real content and therefore stays local.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.graph.agents._common import phrase
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType
from app.llm import gateway
from app.llm.tags import CLOUD_CREATIVE_ROUTE, LOCAL_PII_ROUTE, PIITag
from app.observability.langfuse_cb import litellm_metadata

_CORPUS = [SourceType.MILESTONE.value, SourceType.CAPTION.value, SourceType.CHAT.value]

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

CLICHES = [
    "today i marry my best friend", "my best friend", "you are my everything",
    "my better half", "two become one", "two hearts become one",
    "can't imagine my life without you", "cannot imagine my life without you",
    "through thick and thin", "you complete me", "soulmate", "happily ever after",
    "from this day forward", "love and cherish", "my rock", "meant to be",
    "written in the stars", "perfect for each other", "love of my life",
    "one true love", "my one and only",
]

_HEDGES = [" really ", " very ", " just ", " sort of ", " kind of ", "i think ", "i guess "]


@dataclass
class Moment:
    text: str
    source: str
    source_type: str
    score: float


# ---------------------------------------------------------------------------
# 1. Moment surfacing — grounded retrieval, nothing invented. LOCAL.
# ---------------------------------------------------------------------------
def surface_moments(query: str, *, k: int = 8) -> dict:
    res = rag_search(query or "first date trip proposal inside jokes favourite", source_types=_CORPUS, k=k)
    moments = [
        Moment(text=c.text, source=c.source, source_type=c.source_type, score=s)
        for c, s in zip(res.chunks, res.scores)
    ]
    return {
        "moments": [m.__dict__ for m in moments],
        "pii_in_context": res.pii_in_context or bool(moments),
    }


# ---------------------------------------------------------------------------
# 2. Draft assistance — variants from the user's picked moments. LOCAL.
# ---------------------------------------------------------------------------
def _tone_label(tone: float) -> str:
    if tone < 0.34:
        return "playful"
    if tone < 0.67:
        return "warm"
    return "solemn"


def draft_vows(*, moments: list[str], tone: float = 0.5, words: int = 180, kind: str = "vows",
               trace_id: str | None = None) -> dict:
    label = _tone_label(tone)
    picked = "\n".join(f"- {m}" for m in moments) or "(none selected)"
    target = "personal letter" if kind == "letter" else "set of wedding vows"
    prompt = (
        f"Help draft a {target}, ~{words} words, in a {label} tone. Use ONLY these "
        f"real moments the author chose:\n{picked}\n\n{ANTI_AI_VOICE_RULES}\n\n"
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
        return ["(Pick a few moments on the left and I'll help you start.)"]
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
# 3. Anti-"AI voice" pass on REAL content -> LOCAL. (Generic rules are NON_PII.)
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
# Helpers + tone rubric (shared with the eval harness)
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
    for h in _HEDGES:
        cleaned = re.sub(h, " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip().strip(",.")
    short = ". ".join(s.strip() for s in re.split(r"[.!?]", cleaned) if s.strip())
    return [cleaned or text, short or text]


def score_tone(text: str) -> dict:
    """Heuristic rubric: clichés down-score; concrete specifics up-score.
    Used by the LangSmith eval harness to catch 'Hallmark mush' regressions."""
    low = text.lower()
    cliche = sum(1 for c in CLICHES if c in low)
    words = max(len(text.split()), 1)
    specifics = (
        len(re.findall(r"[A-Z][a-z]{2,}", text))  # proper-ish nouns
        + len(re.findall(r"\d+", text))  # dates/numbers
        + text.count('"') + text.count("'")  # quoted/diction
    )
    specificity_density = specifics / words
    ai_sounding = bool((cliche >= 1 and specificity_density < 0.06) or cliche >= 2)
    score = round(specificity_density * 10 - cliche * 1.5, 3)
    return {
        "cliche_count": cliche,
        "specificity_density": round(specificity_density, 3),
        "ai_sounding": ai_sounding,
        "score": score,
        "words": words,
    }
