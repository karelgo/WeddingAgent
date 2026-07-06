"""Deterministic analysis tests — pure functions, no model, no PII risk."""

from __future__ import annotations

from app.modules import analysis


def test_find_cliches_locates_spans():
    text = "You are my soulmate and my best friend forever."
    spans = analysis.find_cliches(text)
    phrases = {s["phrase"].lower() for s in spans}
    assert "soulmate" in phrases
    assert "my best friend" in phrases
    for s in spans:
        assert text[s["start"]:s["end"]].lower() == s["phrase"].lower()
        assert s["hint"]


def test_find_cliches_no_double_count_of_contained_phrase():
    # "my best friend" sits inside the longer "today i marry my best friend"
    spans = analysis.find_cliches("Today I marry my best friend.")
    phrases = [s["phrase"].lower() for s in spans]
    assert "today i marry my best friend" in phrases
    assert "my best friend" not in phrases  # contained -> not separately reported


def test_reading_stats_estimates_time():
    text = " ".join(["word"] * 105)
    stats = analysis.reading_stats(text, wpm=105)
    assert stats["words"] == 105
    assert stats["reading_seconds"] == 60
    assert stats["reading_time"] == "1 min"


def test_detect_promises():
    text = "I promise to make the tea. You are wonderful. I will always fight fair. I'll cook Tuesdays."
    promises = analysis.detect_promises(text)
    assert len(promises) == 3
    assert any("tea" in p for p in promises)
    assert not any("wonderful" in p for p in promises)


def test_analyze_combines_everything():
    text = "We got lost near the Trevose lighthouse in 2020. I promise to keep the good cereal in the cupboard."
    out = analysis.analyze(text)
    assert out["promise_count"] == 1
    assert out["cliche_count"] == 0
    assert out["stats"]["words"] > 0
    assert out["sounds_like_you"] is True
    assert "tone" in out and "cliches" in out
