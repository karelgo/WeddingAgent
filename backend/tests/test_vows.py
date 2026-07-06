"""Vow writing tests — offline. Verifies grounding, the local-route invariant for
personal content, and the tone rubric that guards against AI-sounding mush.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.ingest import embed
from app.ingest.sample import sample_documents
from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.modules import vows

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _seed_and_offline(monkeypatch):
    embed.get_shared_store.cache_clear()
    embed.get_shared_embedder.cache_clear()
    embed.ingest(
        sample_documents(),
        embedder=embed.get_shared_embedder(),
        store=embed.get_shared_store(),
    )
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


def test_surface_moments_is_grounded_with_sources():
    out = vows.surface_moments("the proposal at the lighthouse and the thermos note")
    assert out["moments"], "should surface at least one moment"
    assert out["pii_in_context"] is True
    for m in out["moments"]:
        assert m["text"] and m["source"]  # grounded snippet + provenance


def test_humanize_personal_content_stays_local(enforce_spy):
    vows.humanize("Today I marry my best friend, my soulmate, my everything.")
    assert enforce_spy
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)
    assert all(tag == PIITag.PII for tag, _ in enforce_spy)


def test_draft_uses_local_route_and_returns_variants(enforce_spy):
    res = vows.draft_vows(
        moments=["lost near the Trevose lighthouse in the rain", "cereal at midnight"],
        tone=0.3,
        words=120,
    )
    assert res["variants"] and all(v.strip() for v in res["variants"])
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)
    assert all(tag == PIITag.PII for tag, _ in enforce_spy)


def test_draft_accepts_structure_and_addressee(enforce_spy):
    res = vows.draft_vows(
        moments=["the note in the thermos"],
        structure=["Open", "Promise", "Close"],
        to_name="Sam",
        words=100,
    )
    assert res["variants"]
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)


def test_outline_returns_sections_and_stays_local(enforce_spy):
    out = vows.outline(moments=["the risotto disaster", "cereal o'clock"], kind="vows")
    assert out["sections"] and all(s["title"] for s in out["sections"])
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)


def test_translate_stays_local_and_falls_back_offline(enforce_spy):
    original = "I promise to keep the good cereal in the cupboard."
    out = vows.translate(original, language="Spanish")
    assert out["language"] == "Spanish"
    assert out["text"] == original  # offline fallback returns the source unchanged
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)


def test_humanize_declichés_in_fallback():
    out = vows.humanize("You are my soulmate and my better half, my best friend forever.")
    joined = " ".join(out["variants"]).lower()
    assert "soulmate" not in joined
    assert "best friend" not in joined


def test_score_tone_separates_human_from_ai():
    human = "We got lost near the Trevose lighthouse in 2020 and you've teased me about it since."
    ai = "Today I marry my best friend, my soulmate, my everything, happily ever after."
    assert vows.score_tone(ai)["ai_sounding"] is True
    assert vows.score_tone(human)["ai_sounding"] is False
    assert vows.score_tone(human)["score"] > vows.score_tone(ai)["score"]


def test_rubric_accuracy_on_dataset():
    path = ROOT / "evals" / "datasets" / "vow_tone.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    correct = 0
    for r in rows:
        pred = "ai" if vows.score_tone(r["text"])["ai_sounding"] else "human"
        correct += pred == r["label"]
    assert correct / len(rows) >= 0.85
