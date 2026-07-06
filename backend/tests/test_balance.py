"""Partner-balance tests — deterministic; no model, no content leakage."""

from __future__ import annotations

from app.llm import gateway
from app.modules import balance


def test_balance_makes_no_model_call(monkeypatch):
    """The harmony check must never touch a model — it's metrics only."""
    called = {"n": 0}
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: called.__setitem__("n", called["n"] + 1))
    balance.harmony("a b c d e f", "g h i j k l")
    assert called["n"] == 0


def test_detects_shared_phrases():
    a = "I promise to love and cherish you from this day forward and always."
    b = "Today I vow to love and cherish you from this day forward, my friend."
    out = balance.harmony(a, b)
    assert out["shared_phrases"]
    assert any("cherish you from this day forward" in p for p in out["shared_phrases"])


def test_length_gap_flagged():
    short = "I promise to stay. I choose you."
    long = " ".join(["I promise to keep choosing you on every ordinary day."] * 12)
    out = balance.harmony(short, long, name_a="Sam", name_b="Alex")
    assert out["gaps"]["length_pct"] >= 40
    assert out["score"] < 80
    assert any("longer" in t.lower() for t in out["tips"])


def test_balanced_pair_scores_high():
    a = "We got lost near the lighthouse in 2020. I promise to make the tea on bad days."
    b = "You burnt the risotto in 2022. I promise to keep the good cereal in the cupboard."
    out = balance.harmony(a, b)
    assert out["score"] >= 70
    assert out["verdict"]


def test_empty_drafts():
    out = balance.harmony("", "")
    assert "Add both drafts" in out["verdict"]
