"""Graph routing tests: each intent reaches its specialist, and PII context
forces the local route. Offline — the model seam is mocked.
"""

from __future__ import annotations

import pytest

from app.graph import supervisor
from app.graph.supervisor import classify_intent, run_turn
from app.ingest import embed
from app.ingest.sample import sample_documents
from app.llm import gateway
from app.llm.tags import CLOUD_CREATIVE_ROUTE, LOCAL_PII_ROUTE, PIITag


@pytest.fixture(autouse=True)
def _seed_and_mock(monkeypatch):
    # Fresh shared store/embedder, seeded with the sample corpus (hashing+memory).
    embed.get_shared_store.cache_clear()
    embed.get_shared_embedder.cache_clear()
    embed.ingest(
        sample_documents(),
        embedder=embed.get_shared_embedder(),
        store=embed.get_shared_store(),
    )
    gateway._authorized_route.set(None)
    # Echo the route so we can confirm the model path (not the fallback) ran.
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: "ANSWER via " + kw["route"])
    # No Langfuse in tests: stub the per-turn trace (returns id, no handler).
    monkeypatch.setattr(supervisor, "start_trace", lambda **k: ("test-trace", None))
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


# --- intent classification --------------------------------------------------
@pytest.mark.parametrize(
    "text,expected",
    [
        ("What's the vendor status and any gaps in our day-of timeline?", "logistics"),
        ("How much have we spent and are we over budget in any category?", "budget"),
        ("How many RSVPs do we have and what dietary needs should catering know?", "guest"),
        ("Help me write my vows", "surprise"),
        ("Generate the Story of Us quiz", "surprise"),
    ],
)
def test_classify_intent(text, expected):
    assert classify_intent(text, use_llm=False) == expected


# --- routing through the compiled graph ------------------------------------
@pytest.mark.parametrize(
    "text,intent",
    [
        ("What's the vendor status and any gaps in our day-of timeline?", "logistics"),
        ("Are we over budget in any category?", "budget"),
        ("How many RSVPs and what dietary needs are there?", "guest"),
        ("Help me write my vows", "surprise"),
    ],
)
def test_graph_routes_each_intent(text, intent):
    out = run_turn(text)
    assert out["intent"] == intent
    assert out["result"].strip()  # produced an answer
    assert out["route_used"] == LOCAL_PII_ROUTE  # everything stays local


def test_pii_context_forces_local_route(enforce_spy):
    run_turn("How many RSVPs and what dietary needs are there?")  # guest -> PII
    run_turn("Are we over budget anywhere?")  # budget -> PII

    assert enforce_spy, "the guard should be invoked for agent phrasing"
    assert all(route == LOCAL_PII_ROUTE for _, route in enforce_spy)
    assert all(tag == PIITag.PII for tag, _ in enforce_spy)
    assert all(route != CLOUD_CREATIVE_ROUTE for _, route in enforce_spy)


def test_logistics_output_is_grounded_and_pii_flagged():
    out = run_turn("What's the vendor status and timeline gaps?")
    assert out["pii_in_context"] is True  # contracts/budget are PII
    assert out["retrieved_docs"]  # surfaced sources
    assert out["route_used"] == LOCAL_PII_ROUTE


def test_model_path_used_when_available():
    out = run_turn("Are we over budget?")
    assert "ANSWER via local-pii" in out["result"]


def test_surprise_routes_and_stays_local():
    out = run_turn("Can you help with the Story of Us reveal and quiz?")
    assert out["intent"] == "surprise"
    assert out["pii_in_context"] is True
    assert out["route_used"] == LOCAL_PII_ROUTE
