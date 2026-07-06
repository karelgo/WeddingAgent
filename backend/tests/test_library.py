"""Inspiration-library tests — the generic (non-PII) content the studio serves."""

from __future__ import annotations

from app.modules import library


def test_traditions_present_and_well_formed():
    trads = library.list_traditions()
    ids = {t["id"] for t in trads}
    assert {"secular", "christian-protestant", "hindu", "quaker", "renewal"} <= ids
    for t in trads:
        assert t["name"] and t["blurb"] and t["structure"] and t["example"]
        assert t["note"]  # every tradition carries an authenticity/respect note


def test_get_tradition_and_unknown():
    assert library.get_tradition("secular")["id"] == "secular"
    assert library.get_tradition("does-not-exist") is None


def test_templates_have_sections():
    tpls = library.list_templates()
    assert tpls
    for t in tpls:
        assert t["sections"] and all(s["title"] and s["guidance"] for s in t["sections"])


def test_quotes_filter_by_theme():
    all_quotes = library.quotes()
    assert all_quotes
    themed = library.quotes("commitment")
    assert themed and all("commitment" in [x.lower() for x in q["themes"]] for q in themed)


def test_prompts_and_search():
    assert library.prompts()
    assert library.prompts("the-future")
    hits = library.search("lighthouse")  # from the modern-personal example
    assert "traditions" in hits
    res = library.search("quaker")
    assert any(t["id"] == "quaker" for t in res["traditions"])
