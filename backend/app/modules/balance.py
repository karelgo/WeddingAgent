"""Partner balance / harmony — compare two vow drafts without either partner
reading the other's words.

Couples often want their vows to *match* — similar length, a similar number of
promises, no accidentally-identical lines — while keeping the actual words a
surprise until the day. This module returns comparative metrics and flags shared
phrasing, all computed locally with no model call, so nothing personal needs to
leave the machine and neither draft is exposed to the other partner in the UI.
"""

from __future__ import annotations

import re

from app.modules import analysis

_STOP = {
    "the", "and", "a", "to", "of", "i", "you", "my", "me", "we", "our", "in", "on",
    "that", "is", "it", "for", "with", "as", "your", "will", "be", "have", "this",
}


def _profile(text: str, *, wpm: int) -> dict:
    a = analysis.analyze(text, wpm=wpm)
    return {
        "words": a["stats"]["words"],
        "reading_seconds": a["stats"]["reading_seconds"],
        "reading_time": a["stats"]["reading_time"],
        "sentences": a["stats"]["sentences"],
        "promises": a["promise_count"],
        "cliches": a["cliche_count"],
        "tone_score": a["tone"]["score"],
        "sounds_like_you": a["sounds_like_you"],
    }


def _norm_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _shared_phrases(a: str, b: str, *, min_n: int = 4, max_n: int = 9) -> list[str]:
    """Word n-grams (length 4-9) that appear in BOTH drafts and aren't pure
    stopwords — i.e. lines the two of you accidentally wrote the same."""
    ta, tb = _norm_tokens(a), _norm_tokens(b)

    def grams(toks: list[str]) -> set[str]:
        out: set[str] = set()
        for n in range(min_n, max_n + 1):
            for i in range(len(toks) - n + 1):
                out.add(" ".join(toks[i:i + n]))
        return out

    common = grams(ta) & grams(tb)
    # Keep only phrases with real content words.
    meaningful = [g for g in common if sum(1 for w in g.split() if w not in _STOP) >= 2]
    # Drop phrases fully contained in a longer shared phrase.
    meaningful.sort(key=lambda g: -len(g))
    kept: list[str] = []
    for g in meaningful:
        if any(g in longer and g != longer for longer in kept):
            continue
        kept.append(g)
    return kept[:6]


def _pct_gap(x: int, y: int) -> float:
    hi = max(x, y, 1)
    return round(abs(x - y) / hi * 100)


def harmony(draft_a: str, draft_b: str, *, name_a: str = "Partner A", name_b: str = "Partner B",
            wpm: int = 105) -> dict:
    pa = _profile(draft_a, wpm=wpm)
    pb = _profile(draft_b, wpm=wpm)

    length_gap_pct = _pct_gap(pa["words"], pb["words"])
    time_gap = abs(pa["reading_seconds"] - pb["reading_seconds"])
    promise_gap = abs(pa["promises"] - pb["promises"])
    shared = _shared_phrases(draft_a, draft_b)

    tips: list[str] = []
    if length_gap_pct >= 40 and min(pa["words"], pb["words"]) > 0:
        longer, shorter = (name_a, name_b) if pa["words"] > pb["words"] else (name_b, name_a)
        tips.append(f"{longer}'s vows are much longer than {shorter}'s. Even them out so one person isn't left standing.")
    if promise_gap >= 2:
        tips.append("You've made a different number of explicit promises. Aim for a similar count so it feels mutual.")
    if shared:
        tips.append(f"You both wrote near-identical lines (e.g. \"{shared[0]}\"). Change one so they don't echo.")
    if pa["cliches"] + pb["cliches"] > 0:
        tips.append("At least one draft still leans on clichés — run it through the de-cliché pass.")
    if not tips:
        tips.append("Nicely balanced — similar length, similar promises, and no accidental twin lines.")

    # A 0-100 harmony score: high when lengths/promises align and no long echoes.
    score = 100
    score -= min(length_gap_pct, 60) * 0.6
    score -= promise_gap * 8
    score -= sum(len(p.split()) for p in shared) * 2
    score = max(0, min(100, round(score)))

    if min(pa["words"], pb["words"]) == 0:
        verdict = "Add both drafts to compare."
    elif score >= 80:
        verdict = "In harmony 💞"
    elif score >= 55:
        verdict = "Close — a couple of tweaks"
    else:
        verdict = "Out of balance"

    return {
        "score": score,
        "verdict": verdict,
        "partners": {
            name_a: pa,
            name_b: pb,
        },
        "gaps": {
            "length_pct": length_gap_pct,
            "time_seconds": time_gap,
            "promises": promise_gap,
        },
        "shared_phrases": shared,
        "tips": tips,
    }
