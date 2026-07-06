"""Deterministic vow analysis — offline, no model, no PII risk.

Everything here is pure text computation: cliché detection, the tone rubric,
reading-time estimation, promise extraction, and a combined `analyze()` report.
The writing/critique/delivery/balance modules all build on these primitives so
the numbers a user sees are stable, explainable, and never invented by a model.
"""

from __future__ import annotations

import re

# Wedding clichés — the "Hallmark mush" the studio is built to help you avoid.
CLICHES: list[str] = [
    "today i marry my best friend", "my best friend", "you are my everything",
    "my better half", "two become one", "two hearts become one",
    "can't imagine my life without you", "cannot imagine my life without you",
    "through thick and thin", "you complete me", "soulmate", "happily ever after",
    "from this day forward", "love and cherish", "my rock", "meant to be",
    "written in the stars", "perfect for each other", "love of my life",
    "one true love", "my one and only", "forever and always", "partner in crime",
    "you had me at hello", "the one", "made for each other", "till death do us part",
]

# Gentle rewrite hints for the most common offenders (inline highlighting).
CLICHE_HINTS: dict[str, str] = {
    "my best friend": "Say what you actually do together instead.",
    "you are my everything": "Name one concrete thing, not everything.",
    "soulmate": "Too abstract — swap for a specific reason.",
    "you complete me": "Show it with an example, don't state it.",
    "happily ever after": "Cut the fairy-tale ending; be real about the work.",
    "my rock": "Describe the moment they were steady for you.",
    "love of my life": "Earn it with a detail; the phrase alone is filler.",
    "forever and always": "Vague — promise something specific instead.",
    "meant to be": "Fate is a cliché; tell the actual story.",
    "partner in crime": "Overused — what do you two really get up to?",
}

HEDGES: list[str] = [" really ", " very ", " just ", " sort of ", " kind of ", "i think ", "i guess "]


def sentences(text: str) -> list[str]:
    """Split into sentences on ., !, ? — keeping it simple and offline."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if s.strip()]


def find_cliches(text: str) -> list[dict]:
    """Locate cliché phrases with character spans, for inline highlighting.

    Overlapping matches are resolved in favour of the longer phrase so
    'my best friend' isn't double-counted inside a longer cliché.
    """
    low = text.lower()
    spans: list[dict] = []
    for phrase in CLICHES:
        start = 0
        while True:
            idx = low.find(phrase, start)
            if idx == -1:
                break
            spans.append(
                {
                    "phrase": text[idx:idx + len(phrase)],
                    "start": idx,
                    "end": idx + len(phrase),
                    "hint": CLICHE_HINTS.get(phrase, "A wedding cliché — make it specific to you."),
                }
            )
            start = idx + len(phrase)
    # Drop spans fully contained in a longer one.
    spans.sort(key=lambda s: (s["start"], -(s["end"] - s["start"])))
    kept: list[dict] = []
    for s in spans:
        if any(k["start"] <= s["start"] and s["end"] <= k["end"] and k is not s for k in kept):
            continue
        if any(k["start"] <= s["start"] < k["end"] for k in kept):
            continue
        kept.append(s)
    return kept


def score_tone(text: str) -> dict:
    """Heuristic rubric: clichés down-score; concrete specifics up-score.

    Used by the LangSmith eval harness to catch 'Hallmark mush' regressions, and
    surfaced in the UI as a live 'sounds like you' signal.
    """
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


def reading_stats(text: str, *, wpm: int = 105) -> dict:
    """Estimate spoken reading time and sentence-length distribution.

    `wpm` defaults to a natural, emotional delivery pace (slower than silent
    reading), so the estimate matches saying vows out loud at the altar.
    """
    sents = sentences(text)
    words = len(text.split())
    seconds = round(words / max(wpm, 1) * 60) if words else 0
    lengths = [len(s.split()) for s in sents] or [0]
    return {
        "words": words,
        "characters": len(text),
        "sentences": len(sents),
        "reading_seconds": seconds,
        "reading_time": _fmt_seconds(seconds),
        "wpm": wpm,
        "avg_sentence_words": round(sum(lengths) / len(lengths), 1),
        "longest_sentence_words": max(lengths),
    }


def _fmt_seconds(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} sec"
    m, s = divmod(seconds, 60)
    return f"{m} min" + (f" {s} sec" if s else "")


_PROMISE_RE = re.compile(
    r"^\s*(i\s+(will|promise|vow|won't|will\s+never|choose|swear|pledge|shall)\b|i'll\b|i\s+do\b)",
    re.IGNORECASE,
)


def detect_promises(text: str) -> list[str]:
    """Pull out sentences that read as an explicit promise ('I promise to…')."""
    return [s for s in sentences(text) if _PROMISE_RE.match(s)]


def analyze(text: str, *, wpm: int = 105) -> dict:
    """The full deterministic report the /vows/analyze endpoint returns."""
    tone = score_tone(text)
    stats = reading_stats(text, wpm=wpm)
    cliches = find_cliches(text)
    promises = detect_promises(text)
    return {
        "tone": tone,
        "stats": stats,
        "cliches": cliches,
        "cliche_count": len(cliches),
        "promises": promises,
        "promise_count": len(promises),
        "hedges": [h.strip() for h in HEDGES if h in f" {text.lower()} "],
        "sounds_like_you": not tone["ai_sounding"] and stats["words"] > 0,
    }
