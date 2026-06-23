"""Story of Us + API tests. Offline (model seam returns "" -> deterministic
fallbacks). Verifies the approval gate: no public reveal until approved.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.ingest import embed
from app.ingest.sample import sample_documents
from app.llm import gateway
from app.main import create_app
from app.modules import story_of_us as story


@pytest.fixture
def client(monkeypatch, tmp_path):
    embed.get_shared_store.cache_clear()
    embed.get_shared_embedder.cache_clear()
    story._store = story.StoryStore(tmp_path / "story.json")
    # Force the deterministic fallback path (no model server in tests).
    monkeypatch.setattr(gateway, "_litellm_completion", lambda **kw: "")
    with TestClient(create_app()) as c:  # lifespan seeds the shared store
        yield c
    story._store = None


def test_reveal_blocked_until_approved(client):
    assert client.get("/story/public").status_code == 409  # nothing generated

    gen = client.post("/story/generate")
    assert gen.status_code == 200
    draft = gen.json()
    assert len(draft["chapters"]) == 4
    assert len(draft["quiz"]) >= 8
    assert draft["approved"] is False

    assert client.get("/story/public").status_code == 409  # generated but not approved

    appr = client.post("/story/approve")
    assert appr.status_code == 200 and appr.json()["approved"] is True

    pub = client.get("/story/public")
    assert pub.status_code == 200
    payload = pub.json()
    assert len(payload["chapters"]) == 4
    # The reveal must NOT leak quiz answers.
    assert all("answer_index" not in q for q in payload["quiz"])
    assert all(q["options"] for q in payload["quiz"])


def test_edit_unapproves_and_reblocks(client):
    client.post("/story/generate")
    client.post("/story/approve")
    assert client.get("/story/public").status_code == 200

    draft = client.get("/story/draft").json()
    edited = [
        {"title": c["title"], "body": "Edited: " + c["body"][:30], "sources": c["sources"]}
        for c in draft["chapters"]
    ]
    res = client.put("/story/draft", json={"chapters": edited})
    assert res.status_code == 200
    assert res.json()["approved"] is False
    assert client.get("/story/public").status_code == 409  # must re-approve


def test_quiz_scoring(client):
    client.post("/story/generate")
    client.post("/story/approve")
    draft = client.get("/story/draft").json()

    all_correct = {str(i): q["answer_index"] for i, q in enumerate(draft["quiz"])}
    res = client.post("/story/quiz/score", json={"answers": all_correct}).json()
    assert res["score"] == res["total"] == len(draft["quiz"])

    all_wrong = {
        str(i): (q["answer_index"] + 1) % len(q["options"]) for i, q in enumerate(draft["quiz"])
    }
    res2 = client.post("/story/quiz/score", json={"answers": all_wrong}).json()
    assert res2["score"] < res2["total"]


def test_chat_endpoint_routes_and_stays_local(client):
    res = client.post("/chat", json={"message": "Are we over budget anywhere?"})
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "budget"
    assert body["route_used"] == "local-pii"
    assert body["pii_in_context"] is True
    assert body["result"].strip()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"
