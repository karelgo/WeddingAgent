"""Delivery-coach tests — deterministic; no model call."""

from __future__ import annotations

from app.modules import delivery


def test_rehearsal_marks_breaths_and_beats():
    text = "It was raining, and you smiled. I promise to stay. You are the best plan I never made."
    out = delivery.rehearsal(text)
    assert "/" in out["marked_text"]        # clause breath
    assert "//" in out["marked_text"]       # sentence pause
    assert out["stats"]["reading_seconds"] > 0
    assert out["beats"]                      # at least an opener + closer beat
    assert any("last line" in b["note"].lower() for b in out["beats"])
    assert out["tips"]


def test_rehearsal_flags_a_promise_beat():
    out = delivery.rehearsal("I promise to always make the tea when the news is bad.")
    assert any("promise" in b["note"].lower() for b in out["beats"])


def test_teleprompter_makes_short_lines():
    text = "We got hopelessly lost near the Trevose lighthouse in the rain, and I have loved it ever since."
    out = delivery.teleprompter(text, max_words_per_line=6)
    assert out["lines"]
    assert all(len(line.split()) <= 6 for line in out["lines"])


def test_empty_text():
    out = delivery.rehearsal("")
    assert out["marked_text"] == ""
    assert out["beats"] == []
