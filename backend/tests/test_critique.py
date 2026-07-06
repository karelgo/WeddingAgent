"""Critique/coach tests — offline. Scores are deterministic; coaching stays local."""

from __future__ import annotations

import pytest

from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.modules import critique


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    gateway._authorized_route.set(None)
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: "")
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


def test_empty_draft_is_handled():
    out = critique.critique("")
    assert out["overall"] == 0
    assert out["suggestions"]


def test_specific_draft_beats_cliche_draft():
    good = (
        "We got lost near the Trevose lighthouse in 2020. I promise to keep the good cereal "
        "in the cupboard. I promise to fight fair. I promise to choose you on the ordinary days."
    )
    mush = "Today I marry my best friend, my soulmate, my everything. You complete me, forever and always."
    assert critique.critique(good)["overall"] > critique.critique(mush)["overall"]
    assert critique.critique(good)["dimensions"]["freshness"] > critique.critique(mush)["dimensions"]["freshness"]


def test_cliche_draft_gets_suggestion_to_replace():
    out = critique.critique("You are my soulmate and my rock, my one true love.")
    text = " ".join(out["suggestions"]).lower()
    assert "cliché" in text or "cliche" in text


def test_coaching_uses_local_route(enforce_spy):
    critique.critique("We ate cereal at midnight after the risotto disaster. I promise to stay.")
    assert enforce_spy
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)
    assert all(tag == PIITag.PII for tag, _ in enforce_spy)
