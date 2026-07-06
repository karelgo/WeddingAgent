"""Delivery coach — reading it out loud without falling apart.

Writing the vows is half of it; saying them is the other half. This module
estimates timing, marks where to breathe and slow down, calls out the emotional
beats, and reformats the text for a phone teleprompter. All deterministic and
offline — no model, no PII leaving the machine.
"""

from __future__ import annotations

import re

from app.modules import analysis
from app.modules.analysis import sentences


def _mark_breaths(text: str) -> str:
    """Insert breath marks: '/' at commas/clauses, '//' at sentence ends."""
    out_sentences = []
    for s in sentences(text):
        marked = re.sub(r"\s*,\s*", " / ", s)
        marked = re.sub(r"\s*[;:]\s*", " / ", marked)
        marked = re.sub(r"[.!?]+$", "", marked).strip()
        out_sentences.append(marked + " //")
    return "\n".join(out_sentences)


def _beats(text: str) -> list[dict]:
    """Emotional-delivery beats tied to specific sentences."""
    sents = sentences(text)
    beats: list[dict] = []
    promises = set(analysis.detect_promises(text))
    for i, s in enumerate(sents):
        note = None
        if s in promises:
            note = "A promise — slow right down and mean it."
        elif i == 0:
            note = "Your opener. Breathe first, then start slow."
        elif i == len(sents) - 1:
            note = "The last line — look up, hold their eyes, land it."
        elif len(s.split()) > 22:
            note = "Long sentence — take the breath at the '/' so you don't run out."
        elif s.endswith("?"):
            note = "A question — let it hang for a second."
        if note:
            beats.append({"index": i, "sentence": s, "note": note})
    return beats


BASE_TIPS = [
    "Print it big, double-spaced, on a card — phones die and hands shake.",
    "Read it out loud three times before the day; time it each time.",
    "When you feel the wobble, stop and breathe. The pause reads as love, not a mistake.",
    "Look up at least twice — pick two lines to say straight to them.",
    "Bring a spare copy and give it to your officiant or a friend.",
]


def rehearsal(text: str, *, wpm: int = 105) -> dict:
    stats = analysis.reading_stats(text, wpm=wpm)
    tips = list(BASE_TIPS)
    if stats["longest_sentence_words"] > 25:
        tips.insert(0, "One sentence is very long — consider splitting it so you can breathe.")
    if stats["reading_seconds"] > 180:
        tips.insert(0, f"At ~{stats['reading_time']} this is on the long side for spoken vows; 1-2 minutes lands best.")
    return {
        "stats": stats,
        "marked_text": _mark_breaths(text) if text.strip() else "",
        "beats": _beats(text) if text.strip() else [],
        "tips": tips,
        "legend": {"/": "small breath", "//": "full pause"},
    }


def teleprompter(text: str, *, max_words_per_line: int = 7) -> dict:
    """Reformat into short, glanceable lines that break at natural pauses."""
    lines: list[str] = []
    for s in sentences(text):
        # break on punctuation first, then pack words up to the limit
        clauses = re.split(r"(?<=[,;:])\s+", s)
        for clause in clauses:
            words = clause.split()
            for i in range(0, len(words), max_words_per_line):
                chunk = " ".join(words[i:i + max_words_per_line]).strip()
                if chunk:
                    lines.append(chunk)
    return {
        "lines": lines,
        "reading_stats": analysis.reading_stats(text),
    }
