"""Guided interview tests — offline. Adaptive question selection + synthesis stay
grounded and route personal answers locally.
"""

from __future__ import annotations

import pytest

from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.modules import interview


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    gateway._authorized_route.set(None)
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: "")  # force fallbacks
    yield


@pytest.fixture
def enforce_spy(monkeypatch):
    calls: list[tuple[PIITag, str]] = []
    real = gateway.enforce_route

    def spy(tag, route):
        calls.append((PIITag(tag), route))
        return real(tag, route)

    monkeypatch.setattr(gateway, "enforce_route", spy)
    return calls


def test_starter_questions_and_themes():
    assert len(interview.starter_questions()) == 3
    assert all(q["question"].endswith("?") for q in interview.starter_questions())
    assert interview.themes()


def test_next_question_advances_to_least_covered_theme():
    q0 = interview.next_question([])
    assert q0["question"]
    answered = [{"theme": q0["theme"], "label": q0["label"], "question": q0["question"], "answer": "short"}]
    q1 = interview.next_question(answered)
    # a one-word answer shouldn't trigger the adaptive follow-up; it advances themes
    assert q1["theme"] != q0["theme"]
    assert q1["answered"] == 1


def test_adaptive_followup_on_substantive_answer_stays_local(enforce_spy):
    answers = [{
        "theme": "how-you-met", "label": "How you met",
        "question": "Where did you meet?",
        "answer": "We met at Café Lumen reaching for the last oat-milk cortado in October 2019.",
    }]
    q = interview.next_question(answers)
    assert q["question"]
    assert enforce_spy and all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)
    assert all(tag == PIITag.PII for tag, _ in enforce_spy)


def test_synthesize_moments_offline_extracts_from_answers(enforce_spy):
    answers = [
        {"theme": "everyday", "label": "Ordinary days", "answer": "You steal my grey hoodie on cold mornings and deny it."},
        {"theme": "hard-times", "label": "Hard times", "answer": "When I lost the job you just made tea and sat on the floor with me."},
    ]
    out = interview.synthesize_moments(answers)
    assert out["moments"]
    joined = " ".join(out["moments"]).lower()
    assert "hoodie" in joined or "tea" in joined
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)


def test_synthesize_empty_answers():
    assert interview.synthesize_moments([])["moments"] == []
