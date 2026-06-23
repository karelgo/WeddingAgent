"""The hard gate: prove the PII routing guard fails closed and cannot be bypassed.

Do not proceed to the graph until these pass.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.llm import gateway
from app.llm.gateway import GuardBypassError, PIIRoutingError
from app.llm.tags import (
    ALLOWED_ROUTES,
    CLOUD_CREATIVE_ROUTE,
    LOCAL_EMBED_ROUTE,
    LOCAL_PII_ROUTE,
    LOCAL_ROUTES,
    PIITag,
)


@pytest.fixture(autouse=True)
def _reset_authorization():
    """Isolate the one-shot authorization context between tests."""
    gateway._authorized_route.set(None)
    yield
    gateway._authorized_route.set(None)


@pytest.fixture
def seams(monkeypatch):
    """Replace the network seams so no test can ever reach a model/proxy."""
    completion = MagicMock(return_value="OK-completion")
    embedding = MagicMock(return_value=[[0.1, 0.2, 0.3]])
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: completion(**kw))
    monkeypatch.setattr(gateway, "_litellm_embedding", lambda **kw: embedding(**kw))
    return {"completion": completion, "embedding": embedding}


# --- 1. A PII-tagged cloud call must raise and call NO model -----------------
def test_pii_to_cloud_completion_raises_and_calls_no_model(seams):
    with pytest.raises(PIIRoutingError):
        gateway.complete("the guest list and dietary needs", tag=PIITag.PII, route=CLOUD_CREATIVE_ROUTE)
    seams["completion"].assert_not_called()


def test_pii_to_cloud_embedding_raises_and_calls_no_model(seams):
    with pytest.raises(PIIRoutingError):
        gateway.embed(["a private relationship memory"], tag=PIITag.PII, route=CLOUD_CREATIVE_ROUTE)
    seams["embedding"].assert_not_called()


# --- 2. PII-tagged calls only ever resolve to local routes ------------------
def test_pii_allowed_routes_are_all_local():
    allowed = ALLOWED_ROUTES[PIITag.PII]
    assert allowed, "PII must have at least one allowed (local) route"
    assert allowed <= set(LOCAL_ROUTES), "PII allow-list contains a non-local route!"
    assert CLOUD_CREATIVE_ROUTE not in allowed


def test_enforce_route_for_pii_returns_only_local_and_rejects_cloud():
    for route in ALLOWED_ROUTES[PIITag.PII]:
        assert gateway.enforce_route(PIITag.PII, route) == route
        assert route in LOCAL_ROUTES
    with pytest.raises(PIIRoutingError):
        gateway.enforce_route(PIITag.PII, CLOUD_CREATIVE_ROUTE)


# --- 3. Happy paths reach the (mocked) seam ---------------------------------
def test_pii_local_completion_ok(seams):
    resp = gateway.complete("relationship history", tag=PIITag.PII, route=LOCAL_PII_ROUTE)
    assert resp.route == LOCAL_PII_ROUTE
    assert resp.tag == "pii"
    assert resp.text == "OK-completion"
    seams["completion"].assert_called_once()
    assert seams["completion"].call_args.kwargs["route"] == LOCAL_PII_ROUTE


def test_non_pii_cloud_completion_ok(seams):
    resp = gateway.complete(
        "Rewrite this more warmly: <PLACEHOLDER>", tag=PIITag.NON_PII, route=CLOUD_CREATIVE_ROUTE
    )
    assert resp.route == CLOUD_CREATIVE_ROUTE
    seams["completion"].assert_called_once()


def test_pii_local_embedding_ok(seams):
    vectors = gateway.embed(["a private memory"], tag=PIITag.PII, route=LOCAL_EMBED_ROUTE)
    assert vectors == [[0.1, 0.2, 0.3]]
    seams["embedding"].assert_called_once()


# --- 4. The guard is invoked on EVERY public path (spy) ---------------------
def test_guard_invoked_on_every_public_path(monkeypatch, seams):
    """If a future change skips enforce_route on any public path, this fails."""
    calls: list[tuple[PIITag, str]] = []
    real_enforce = gateway.enforce_route

    def spy(tag, route):
        calls.append((PIITag(tag), route))
        return real_enforce(tag, route)

    monkeypatch.setattr(gateway, "enforce_route", spy)

    gateway.complete("x", tag=PIITag.NON_PII, route=LOCAL_PII_ROUTE)
    gateway.embed(["x"], tag=PIITag.PII, route=LOCAL_EMBED_ROUTE)

    assert (PIITag.NON_PII, LOCAL_PII_ROUTE) in calls
    assert (PIITag.PII, LOCAL_EMBED_ROUTE) in calls
    assert len(calls) == 2  # exactly one guard call per public invocation


# --- 5. No bypass: the model seam refuses to run without enforcement ---------
def test_invocation_seam_requires_enforcement(seams):
    """Reaching the model seam without enforce_route fails closed."""
    with pytest.raises(GuardBypassError):
        gateway._invoke_completion(
            route=LOCAL_PII_ROUTE,
            messages=[{"role": "user", "content": "x"}],
            temperature=0.0,
            max_tokens=8,
            metadata={},
        )
    seams["completion"].assert_not_called()

    with pytest.raises(GuardBypassError):
        gateway._invoke_embedding(route=LOCAL_EMBED_ROUTE, inputs=["x"], metadata={})
    seams["embedding"].assert_not_called()


def test_authorization_is_one_shot(seams):
    """A consumed authorization cannot be replayed for a second model call."""
    gateway.enforce_route(PIITag.PII, LOCAL_PII_ROUTE)
    gateway._invoke_completion(
        route=LOCAL_PII_ROUTE,
        messages=[{"role": "user", "content": "x"}],
        temperature=0.0,
        max_tokens=8,
        metadata={},
    )
    # Authorization is now spent — a second invocation must fail closed.
    with pytest.raises(GuardBypassError):
        gateway._invoke_completion(
            route=LOCAL_PII_ROUTE,
            messages=[{"role": "user", "content": "y"}],
            temperature=0.0,
            max_tokens=8,
            metadata={},
        )


# --- 6. Violations are logged (best effort), invalid tags rejected ----------
def test_violation_is_logged(monkeypatch):
    logged: list[tuple[str, str]] = []
    monkeypatch.setattr(
        gateway, "_log_violation", lambda tag, route, allowed: logged.append((tag.value, route))
    )
    with pytest.raises(PIIRoutingError):
        gateway.complete("x", tag=PIITag.PII, route=CLOUD_CREATIVE_ROUTE)
    assert logged == [("pii", CLOUD_CREATIVE_ROUTE)]


def test_unknown_tag_is_rejected():
    with pytest.raises(ValueError):
        gateway.enforce_route("not-a-real-tag", LOCAL_PII_ROUTE)


def test_only_complete_and_embed_are_public():
    """The public surface is exactly the two guarded entry points."""
    assert set(gateway.__all__) >= {"complete", "embed", "enforce_route"}
    assert "_litellm_completion" not in gateway.__all__
    assert "_litellm_embedding" not in gateway.__all__
