"""Guided memory interview — the intake that makes vows specific.

Most vows sound generic because people sit down to a blank page and reach for
clichés. This agent does the opposite: it asks warm, concrete questions, one at
a time, adapting to what you just said, and turns your answers into short
"moments" you can build vows from.

The question BANK is generic (NON-PII). Adaptive follow-ups and the synthesis of
answers into moments operate on your real words -> LOCAL route, fail-closed.
"""

from __future__ import annotations

import re

from app.graph.agents._common import phrase

# Ordered themes. Each is a small arc: from how you met to what you promise.
THEMES: list[dict] = [
    {
        "id": "how-you-met",
        "label": "How you met",
        "questions": [
            "Where were you the first time you met, and what do you remember noticing?",
            "What was your very first conversation actually about?",
            "When did you know this one was different?",
        ],
    },
    {
        "id": "everyday",
        "label": "Ordinary days",
        "questions": [
            "What's a small, ordinary thing they do that you'd miss if it stopped?",
            "What does a nothing-special Sunday together look like?",
            "What do you argue about that you secretly love?",
        ],
    },
    {
        "id": "in-jokes",
        "label": "Your private language",
        "questions": [
            "What's a word or phrase only the two of you understand?",
            "What's the story behind an inside joke you still use?",
            "What would your friends say is 'so you two'?",
        ],
    },
    {
        "id": "hard-times",
        "label": "When it got hard",
        "questions": [
            "When was a genuinely hard stretch, and what did they do?",
            "Tell me about a time they showed up for you without being asked.",
            "What did you learn about them on a bad day rather than a good one?",
        ],
    },
    {
        "id": "who-they-are",
        "label": "Who they are",
        "questions": [
            "Finish this: 'You're the kind of person who…'",
            "What do you admire in them that has nothing to do with you?",
            "What's a tiny detail about them that you find impossibly endearing?",
        ],
    },
    {
        "id": "promises",
        "label": "What you promise",
        "questions": [
            "What is one small, keepable thing you promise to do — not a grand vow?",
            "What do you want to protect about your life together?",
            "What do you promise to do when the two of you disagree?",
        ],
    },
    {
        "id": "the-future",
        "label": "The road ahead",
        "questions": [
            "What are you most looking forward to that isn't the wedding day?",
            "Where do you picture the two of you in twenty years, specifically?",
            "What do you hope never changes?",
        ],
    },
]

_BY_ID = {t["id"]: t for t in THEMES}


def themes() -> list[dict]:
    return [{"id": t["id"], "label": t["label"], "count": len(t["questions"])} for t in THEMES]


def starter_questions(n: int = 3) -> list[dict]:
    """The opening set — one from each of the first few themes."""
    return [
        {"theme": t["id"], "label": t["label"], "question": t["questions"][0]}
        for t in THEMES[:n]
    ]


def _theme_progress(answers: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {t["id"]: 0 for t in THEMES}
    for a in answers:
        tid = a.get("theme")
        if tid in counts and (a.get("answer") or "").strip():
            counts[tid] += 1
    return counts


def next_question(answers: list[dict], *, trace_id: str | None = None) -> dict:
    """Pick the next best question.

    Deterministic core: advance to the least-covered theme so the interview
    stays balanced. If the couple's last answer is substantive, ask the local
    model for one adaptive follow-up grounded in what they just said; otherwise
    fall back to the next scripted question. Never blocks — always returns a
    question even fully offline.
    """
    progress = _theme_progress(answers)
    # Choose the earliest theme with the fewest answers so far.
    theme = min(THEMES, key=lambda t: (progress[t["id"]], THEMES.index(t)))
    tid = theme["id"]
    used = {a.get("question") for a in answers if a.get("theme") == tid}
    scripted = next((q for q in theme["questions"] if q not in used), theme["questions"][-1])

    last = answers[-1] if answers else None
    if last and len((last.get("answer") or "").split()) >= 8:
        prompt = (
            f"You are a gentle wedding-vow interviewer. The theme is '{theme['label']}'.\n"
            f"They just answered: \"{last.get('answer')}\"\n\n"
            "Ask ONE short, warm follow-up question that digs for a concrete, specific "
            "detail (a place, an object, a line of dialogue). One sentence, ending in '?'."
        )
        text, _route = phrase(
            prompt,
            pii_in_context=True,  # their answer is personal -> local
            system="You ask one short, specific question. No preamble.",
            fallback=scripted,
            trace_id=trace_id,
            name="interview-followup",
            temperature=0.5,
            max_tokens=60,
        )
        question = _clean_question(text) or scripted
    else:
        question = scripted

    return {
        "theme": tid,
        "label": theme["label"],
        "question": question,
        "progress": progress,
        "answered": sum(progress.values()),
    }


def _clean_question(text: str) -> str:
    text = (text or "").strip().strip('"').split("\n")[0].strip()
    if text and not text.endswith("?"):
        # keep only up to the first question mark if the model rambled
        m = re.search(r"^(.*?\?)", text)
        text = m.group(1) if m else text
    return text


def synthesize_moments(answers: list[dict], *, trace_id: str | None = None) -> dict:
    """Turn interview answers into short, first-person 'moment' bullets.

    LOCAL route (real content). Offline fallback lifts the most concrete
    sentence from each answer verbatim — no invention.
    """
    filled = [a for a in answers if (a.get("answer") or "").strip()]
    if not filled:
        return {"moments": []}

    joined = "\n".join(f"[{a.get('label', a.get('theme', ''))}] {a['answer']}" for a in filled)
    prompt = (
        "Below are a person's answers about their relationship. Turn them into a list "
        "of short, concrete 'moments' — one line each, in the author's own words, keeping "
        "every specific detail (places, objects, quotes). Do NOT invent anything, do NOT "
        "add clichés. Just distil. One moment per line, no numbering.\n\n" + joined
    )
    fallback = "\n".join(f"- {_pick_sentence(a['answer'])}" for a in filled)
    text, _route = phrase(
        prompt,
        pii_in_context=True,
        system="You distil real answers into concrete moments. Never invent details.",
        fallback=fallback,
        trace_id=trace_id,
        name="interview-synthesis",
        temperature=0.3,
        max_tokens=600,
    )
    moments = [re.sub(r"^\s*[-*\d.)]+\s*", "", ln).strip() for ln in text.splitlines()]
    moments = [m for m in moments if len(m.split()) >= 3]
    return {"moments": moments or [_pick_sentence(a["answer"]) for a in filled]}


def _pick_sentence(answer: str) -> str:
    """Most 'concrete' sentence: prefer one with a capitalised word or a number."""
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s.strip()]
    if not parts:
        return answer.strip()
    return max(parts, key=lambda s: len(re.findall(r"[A-Z][a-z]{2,}|\d+", s)) * 3 + len(s.split()))
