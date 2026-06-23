"""Story of Us — chaptered narrative + guest quiz, generated then HUMAN-EDITED.

Generation runs on the LOCAL PII route (the draft contains personal detail).
Nothing is public until a human approves: `get_public_story()` refuses to return
anything while `approved` is False.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.graph.agents._common import phrase
from app.graph.tools.rag import rag_search
from app.ingest.loaders import SourceType

CHAPTERS = [
    ("How we met", "how we met first date café cortado"),
    ("Becoming us", "first trip together becoming us hike"),
    ("The proposal", "the proposal engaged thermos note lighthouse"),
    ("What's next", "what's next future honeymoon married plans"),
]
_CORPUS_TYPES = [SourceType.MILESTONE.value, SourceType.CAPTION.value, SourceType.CHAT.value]


@dataclass
class Chapter:
    title: str
    body: str
    sources: list[str] = field(default_factory=list)


@dataclass
class QuizQuestion:
    question: str
    options: list[str]
    answer_index: int
    source: str = ""


@dataclass
class StoryDraft:
    id: str
    chapters: list[Chapter]
    quiz: list[QuizQuestion]
    approved: bool = False
    pii_used: bool = True
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------
def _chapter(title: str, query: str, *, trace_id: str | None) -> Chapter:
    res = rag_search(query, source_types=_CORPUS_TYPES, k=3)
    snippets = res.context_text()
    sources = [c.source for c in res.chunks]
    fallback = _compose_fallback(title, res.chunks)
    body, _route = phrase(
        f"Write the '{title}' chapter of a couple's 'Story of Us', in warm, plain, "
        f"specific prose (4-6 sentences). Use ONLY these real moments:\n\n{snippets}\n\n"
        "No wedding clichés. Concrete details over abstractions.",
        pii_in_context=True,  # personal detail -> local route
        system="You write a heartfelt but understated relationship narrative.",
        fallback=fallback,
        trace_id=trace_id,
        name=f"story-chapter:{title}",
        max_tokens=350,
    )
    return Chapter(title=title, body=body, sources=sources)


def _compose_fallback(title: str, chunks) -> str:
    if not chunks:
        return f"({title}: add milestones, captions, or chat history to generate this chapter.)"
    sentences = []
    for c in chunks[:3]:
        text = re.sub(r"\s+", " ", c.text).strip()
        sentences.append(text[:240])
    return " ".join(sentences)


def generate_story(*, trace_id: str | None = None) -> StoryDraft:
    chapters = [_chapter(title, query, trace_id=trace_id) for title, query in CHAPTERS]
    quiz = _generate_quiz(trace_id=trace_id)
    draft = StoryDraft(id=str(uuid.uuid4()), chapters=chapters, quiz=quiz, approved=False)
    get_store().set(draft)
    return draft


def _generate_quiz(*, trace_id: str | None, n: int = 8) -> list[QuizQuestion]:
    res = rag_search("first date proposal inside jokes trip favourite", source_types=_CORPUS_TYPES, k=8)
    context = res.context_text()
    prompt = (
        f"From these real moments, write {n} fun multiple-choice quiz questions for "
        "wedding guests about the couple. Each has 4 options and exactly one correct "
        "answer grounded in the text. Return ONLY JSON: a list of "
        '{"question","options":[4],"answer_index":0-3,"source"}.\n\n'
        f"Moments:\n{context}"
    )
    text, _route = phrase(
        prompt,
        pii_in_context=True,
        system="You write grounded, specific trivia. Output strict JSON only.",
        fallback="",
        trace_id=trace_id,
        name="story-quiz",
        temperature=0.3,
        max_tokens=1200,
    )
    parsed = _parse_quiz(text)
    return parsed or _fallback_quiz()


def _parse_quiz(text: str) -> list[QuizQuestion]:
    if not text:
        return []
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", cleaned, re.DOTALL)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
    out: list[QuizQuestion] = []
    for q in data if isinstance(data, list) else []:
        try:
            options = [str(o) for o in q["options"]][:4]
            idx = int(q["answer_index"])
            if len(options) >= 2 and 0 <= idx < len(options):
                out.append(
                    QuizQuestion(
                        question=str(q["question"]),
                        options=options,
                        answer_index=idx,
                        source=str(q.get("source", "")),
                    )
                )
        except (KeyError, ValueError, TypeError):
            continue
    return out


def _fallback_quiz() -> list[QuizQuestion]:
    """Grounded fallback for the bundled sample corpus (used when no model)."""
    q = QuizQuestion
    return [
        q("Where did Alex and Sam first meet?",
          ["Café Lumen", "A friend's wedding", "On a dating app", "At the office"], 0, "milestone:How we met"),
        q("What were they both reaching for when they met?",
          ["The last oat-milk cortado", "The same umbrella", "A taxi", "The last seat"], 0, "milestone:How we met"),
        q("Where did Alex propose?",
          ["The Trevose lighthouse", "Café Lumen", "On a beach", "At home"], 0, "milestone:The proposal"),
        q("What was hidden in the thermos?",
          ["A hand-written note", "A ring", "Hot chocolate only", "A photo"], 0, "milestone:The proposal"),
        q("What does 'cereal o'clock' mean to them?",
          ["Give up on the plan and be happy anyway", "Breakfast time", "A band", "A café"], 0, "milestone:The bad-cooking night"),
        q("What disaster started 'cereal o'clock'?",
          ["A risotto that set off the smoke alarms", "A burnt cake", "A flooded kitchen", "A power cut"], 0, "milestone:The bad-cooking night"),
        q("Which documentary do they still argue about?",
          ["Competitive cheese rolling", "Penguins", "A true-crime series", "Cooking shows"], 0, "milestone:How we met"),
        q("What does 'doing a Trevose' mean?",
          ["Confidently going the wrong way", "Packing too much", "Being early", "Forgetting an umbrella"], 0, "milestone:Inside jokes"),
    ]


# ---------------------------------------------------------------------------
# Human edit + approval gate
# ---------------------------------------------------------------------------
def edit_story(*, chapters: list[dict] | None = None, quiz: list[dict] | None = None) -> StoryDraft:
    draft = get_store().get()
    if draft is None:
        raise ValueError("No story draft exists yet. Generate one first.")
    if chapters is not None:
        draft.chapters = [
            Chapter(title=c["title"], body=c["body"], sources=c.get("sources", [])) for c in chapters
        ]
    if quiz is not None:
        draft.quiz = [
            QuizQuestion(
                question=q["question"],
                options=list(q["options"]),
                answer_index=int(q["answer_index"]),
                source=q.get("source", ""),
            )
            for q in quiz
        ]
    # Any edit un-approves: the human must re-approve the changed content.
    draft.approved = False
    draft.updated_at = time.time()
    get_store().set(draft)
    return draft


def approve_story() -> StoryDraft:
    draft = get_store().get()
    if draft is None:
        raise ValueError("No story draft to approve.")
    draft.approved = True
    draft.updated_at = time.time()
    get_store().set(draft)
    return draft


def get_public_story() -> dict | None:
    """The reveal payload — answers stripped. None until a human approves."""
    draft = get_store().get()
    if draft is None or not draft.approved:
        return None
    return {
        "id": draft.id,
        "chapters": [asdict(c) for c in draft.chapters],
        "quiz": [
            {"question": q.question, "options": q.options, "index": i}
            for i, q in enumerate(draft.quiz)
        ],
    }


def score_quiz(answers: dict[int, int]) -> dict:
    """Score guest answers {question_index: chosen_option_index} server-side."""
    draft = get_store().get()
    if draft is None or not draft.approved:
        raise ValueError("Quiz is not published yet.")
    correct = 0
    details = []
    for i, q in enumerate(draft.quiz):
        chosen = answers.get(i, answers.get(str(i)))
        chosen = int(chosen) if chosen is not None else -1
        ok = chosen == q.answer_index
        correct += int(ok)
        details.append({"index": i, "correct": ok, "answer_index": q.answer_index})
    return {"score": correct, "total": len(draft.quiz), "details": details}


# ---------------------------------------------------------------------------
# Store (in-memory + JSON persistence)
# ---------------------------------------------------------------------------
def _default_path() -> Path:
    p = Path(__file__).resolve().parents[2] / "data" / "story.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


class StoryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._draft: StoryDraft | None = None
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
                self._draft = StoryDraft(
                    id=data["id"],
                    chapters=[Chapter(**c) for c in data["chapters"]],
                    quiz=[QuizQuestion(**q) for q in data["quiz"]],
                    approved=data.get("approved", False),
                    pii_used=data.get("pii_used", True),
                    created_at=data.get("created_at", time.time()),
                    updated_at=data.get("updated_at", time.time()),
                )
            except Exception:  # noqa: BLE001
                self._draft = None

    def get(self) -> StoryDraft | None:
        return self._draft

    def set(self, draft: StoryDraft) -> None:
        self._draft = draft
        try:
            self.path.write_text(json.dumps(draft.to_dict(), indent=2))
        except Exception:  # noqa: BLE001 — persistence is best-effort
            pass

    def clear(self) -> None:
        self._draft = None
        try:
            self.path.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001
            pass


_store: StoryStore | None = None


def get_store() -> StoryStore:
    global _store
    if _store is None:
        _store = StoryStore(_default_path())
    return _store
