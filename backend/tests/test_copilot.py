"""Vow-copilot tests — intent routing + PII-forces-local, all offline."""

from __future__ import annotations

import pytest

from app.graph import supervisor
from app.ingest import embed
from app.ingest.sample import sample_documents
from app.llm import gateway


@pytest.fixture(autouse=True)
def _seed_and_offline(monkeypatch):
    embed.get_shared_store.cache_clear()
    embed.get_shared_embedder.cache_clear()
    embed.ingest(sample_documents(), embedder=embed.get_shared_embedder(), store=embed.get_shared_store())
    gateway._authorized_route.set(None)
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: "")  # force fallbacks
    supervisor.get_graph.cache_clear()
    yield


@pytest.mark.parametrize(
    "text,expected",
    [
        ("help me write my vows from scratch", "draft"),
        ("this sounds too generic and cliché", "refine"),
        ("how long will this take to read aloud", "deliver"),
        ("show me some traditional vow examples", "inspire"),
        ("give me interview questions to get started", "interview"),
        ("do our vows match, are they the same length", "balance"),
        ("score my draft and give me honest feedback", "critique"),
        ("what structure or outline should I use", "structure"),
        ("help me remember how we met", "remember"),
    ],
)
def test_intent_classification(text, expected):
    assert supervisor.classify_intent(text, use_llm=False) == expected


def test_run_turn_returns_grounded_answer_with_suggestions():
    out = supervisor.run_turn("help me remember how we met")
    assert out["intent"] == "remember"
    assert out["result"].strip()
    assert out["suggestions"]
    assert out["route_used"].startswith("local")  # personal grounding stays local


def test_run_turn_draft_stays_local_and_grounded():
    out = supervisor.run_turn("help me write a first draft of my vows")
    assert out["intent"] == "draft"
    assert out["result"].strip()
    assert out["route_used"].startswith("local")


def test_unknown_defaults_to_remember():
    assert supervisor.classify_intent("asdf qwerty zzz", use_llm=False) == "remember"
