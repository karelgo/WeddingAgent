"""Vow critic / coach — honest, specific feedback. It does NOT rewrite for you.

A rewrite hands you someone else's words; feedback keeps the vows yours. This
module scores a draft across a few plain dimensions (deterministically, so the
numbers are stable) and adds a short paragraph of targeted coaching from the
LOCAL model — grounded in the draft, so it stays private and fail-closed.
"""

from __future__ import annotations

from app.graph.agents._common import phrase
from app.modules import analysis


def _clamp(x: float) -> int:
    return max(0, min(100, round(x)))


def _dimension_scores(text: str, *, wpm: int, target_seconds: int) -> dict:
    a = analysis.analyze(text, wpm=wpm)
    words = a["stats"]["words"] or 1

    specificity = _clamp(a["tone"]["specificity_density"] * 500)  # ~0.2 density -> 100
    cliche_penalty = min(a["cliche_count"], 4) * 22
    freshness = _clamp(100 - cliche_penalty)
    hedge_penalty = min(len(a["hedges"]), 4) * 12
    voice = _clamp(90 - hedge_penalty - cliche_penalty * 0.4)
    promises = _clamp(min(a["promise_count"], 3) / 3 * 100)

    # Length fit: how close the reading time is to the target.
    secs = a["stats"]["reading_seconds"] or 1
    ratio = secs / max(target_seconds, 1)
    length_fit = _clamp(100 - abs(1 - ratio) * 120)

    # Rhythm: reward varied sentence length (short + long mix).
    avg = a["stats"]["avg_sentence_words"]
    longest = a["stats"]["longest_sentence_words"]
    variety = longest - avg
    rhythm = _clamp(50 + min(variety, 18) * 2.5 - max(avg - 22, 0) * 3)

    overall = _clamp(
        specificity * 0.25 + freshness * 0.22 + voice * 0.18
        + promises * 0.12 + length_fit * 0.13 + rhythm * 0.10
    )
    return {
        "overall": overall,
        "dimensions": {
            "specificity": specificity,
            "freshness": freshness,
            "voice": voice,
            "promises": promises,
            "length_fit": length_fit,
            "rhythm": rhythm,
        },
        "_analysis": a,
    }


def _deterministic_notes(scored: dict, *, target_seconds: int) -> tuple[list[str], list[str]]:
    a = scored["_analysis"]
    d = scored["dimensions"]
    strengths: list[str] = []
    suggestions: list[str] = []

    if d["specificity"] >= 60:
        strengths.append("Strong on concrete detail — the specifics are doing the emotional work.")
    else:
        suggestions.append("Add one more specific, only-you-would-know detail (a place, an object, a line one of you said).")

    if a["cliche_count"] == 0:
        strengths.append("No wedding clichés — it reads like a real person.")
    else:
        phrases = ", ".join(sorted({c["phrase"].lower() for c in a["cliches"]})[:3])
        suggestions.append(f"Replace the clichés ({phrases}) with something specific to the two of you.")

    if a["promise_count"] >= 2:
        strengths.append("Clear promises — the vows actually vow something.")
    elif a["promise_count"] == 0:
        suggestions.append("There's no explicit promise yet. Add 1-3 small, keepable 'I promise to…' lines.")

    if a["hedges"]:
        suggestions.append(f"Cut hedges ({', '.join(a['hedges'])}) — they weaken otherwise honest lines.")

    secs = a["stats"]["reading_seconds"]
    if secs > target_seconds * 1.35:
        suggestions.append(f"It runs ~{a['stats']['reading_time']}; aim nearer {target_seconds // 60} min. Cut the weakest third.")
    elif secs < target_seconds * 0.5 and a["stats"]["words"] > 0:
        suggestions.append(f"It's short (~{a['stats']['reading_time']}). One more concrete beat would give it room to land.")

    if d["rhythm"] < 45:
        suggestions.append("Vary the rhythm — follow a long sentence with a very short one.")

    return strengths, suggestions


def critique(text: str, *, kind: str = "vows", wpm: int = 105, target_seconds: int = 120,
             trace_id: str | None = None) -> dict:
    """Return {overall, dimensions, strengths, suggestions, analysis, coaching}."""
    if not text.strip():
        return {
            "overall": 0, "dimensions": {}, "strengths": [],
            "suggestions": ["Start with one true sentence about a real moment."],
            "analysis": analysis.analyze("", wpm=wpm), "coaching": "",
        }

    scored = _dimension_scores(text, wpm=wpm, target_seconds=target_seconds)
    strengths, suggestions = _deterministic_notes(scored, target_seconds=target_seconds)

    coaching_prompt = (
        f"You are a warm, exacting vow coach. Do NOT rewrite the vows. In 2-3 sentences, "
        f"give the single most useful piece of feedback on this {kind} draft — point at a "
        f"specific line and say how to make it land harder. Be encouraging but honest.\n\n{text}"
    )
    coaching, _route = phrase(
        coaching_prompt,
        pii_in_context=True,  # the draft is personal -> local
        system="You coach; you never rewrite. Reference a specific line.",
        fallback=suggestions[0] if suggestions else strengths[0] if strengths else "",
        trace_id=trace_id,
        name="vow-critique",
        temperature=0.4,
        max_tokens=220,
    )

    return {
        "overall": scored["overall"],
        "dimensions": scored["dimensions"],
        "strengths": strengths,
        "suggestions": suggestions,
        "analysis": scored["_analysis"],
        "coaching": coaching,
    }
