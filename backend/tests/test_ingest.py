"""Ingestion tests — fully offline (HashingEmbedder + InMemoryVectorStore).

Covers: structured loaders, chunking, and the critical invariant that the PII
flag propagates from document -> chunk -> retrieval (`pii_in_context`).
"""

from __future__ import annotations

from app.ingest import embed, loaders
from app.ingest.loaders import IngestDoc, SourceType
from app.ingest.sample import DEFAULT_DATA_DIR, sample_documents


# --- Loaders ----------------------------------------------------------------
def test_guest_loader_parses_fields_and_flags_pii():
    guests, docs = loaders.load_guests(DEFAULT_DATA_DIR / "guests.csv")
    assert len(guests) == 8
    maya = next(g for g in guests if g.name == "Maya Okafor")
    assert maya.rsvp == "yes"
    assert maya.dietary == "vegetarian"
    assert maya.table == "1"
    assert maya.plus_one == "Tom Okafor"
    assert all(d.source_type == SourceType.GUEST and d.is_pii for d in docs)


def test_budget_loader_parses_numbers():
    items, docs = loaders.load_budget(DEFAULT_DATA_DIR / "budget.csv")
    venue = next(i for i in items if i.item == "Sunset Terrace hire")
    assert venue.estimated == 8000.0 and venue.actual == 8200.0 and venue.paid is True
    band = next(i for i in items if "band" in i.item.lower())
    assert band.paid is False
    assert all(d.is_pii for d in docs)


def test_whatsapp_loader_strips_noise_and_keeps_messages():
    doc = loaders.load_whatsapp(DEFAULT_DATA_DIR / "whatsapp_export.txt")
    assert "<Media omitted>" not in doc.text
    assert "cereal o'clock" in doc.text.lower()
    assert set(doc.metadata["participants"]) == {"Alex", "Sam"}
    assert doc.source_type == SourceType.CHAT and doc.is_pii


def test_milestones_split_by_heading():
    docs = loaders.load_milestones(DEFAULT_DATA_DIR / "milestones.md")
    titles = {d.metadata["title"] for d in docs}
    assert {"How we met", "The proposal", "Inside jokes"} <= titles
    assert all(d.source_type == SourceType.MILESTONE and d.is_pii for d in docs)


def test_captions_loader():
    docs = loaders.load_captions(DEFAULT_DATA_DIR / "captions.csv")
    assert len(docs) == 5
    assert any("thermos" in d.text.lower() for d in docs)
    assert all(d.source_type == SourceType.CAPTION for d in docs)


# --- Chunking + PII propagation --------------------------------------------
def test_chunking_splits_long_docs_and_propagates_pii_flag():
    big_pii = IngestDoc(
        text=" ".join(["lighthouse rainy hike"] * 400),
        source="big",
        source_type=SourceType.MILESTONE,
        is_pii=True,
    )
    public = IngestDoc(
        text="rewrite this sentence more warmly with a placeholder",
        source="tmpl",
        source_type=SourceType.OTHER,
        is_pii=False,
    )
    chunks = embed.chunk_documents([big_pii, public])
    assert len([c for c in chunks if c.source == "big"]) > 1  # long doc split
    assert all(c.is_pii for c in chunks if c.source == "big")
    assert all(not c.is_pii for c in chunks if c.source == "tmpl")


def test_chunk_ids_are_stable():
    doc = IngestDoc(text=" ".join(["word"] * 500), source="s", source_type=SourceType.OTHER)
    ids1 = [c.id for c in embed.chunk_documents([doc])]
    ids2 = [c.id for c in embed.chunk_documents([doc])]
    assert ids1 == ids2 and len(ids1) == len(set(ids1))


# --- End-to-end ingest + retrieve (offline) --------------------------------
def test_ingest_and_retrieve_is_grounded_and_pii_aware():
    store = embed.InMemoryVectorStore()
    embedder = embed.HashingEmbedder(dim=256)
    n = embed.ingest(sample_documents(), embedder=embedder, store=store)
    assert n > 0

    res = embed.retrieve(
        "where did the proposal happen lighthouse thermos note",
        embedder=embedder,
        store=store,
        k=3,
    )
    assert res.chunks
    joined = " ".join(c.text.lower() for c in res.chunks)
    assert any(w in joined for w in ("lighthouse", "thermos", "proposal", "note"))
    assert res.pii_in_context is True  # milestones/captions are PII


def test_pii_in_context_false_when_only_non_pii_retrieved():
    store = embed.InMemoryVectorStore()
    embedder = embed.HashingEmbedder(dim=256)
    pii = IngestDoc(
        text="a secret rainy hike near the lighthouse",
        source="m",
        source_type=SourceType.MILESTONE,
        is_pii=True,
    )
    public = IngestDoc(
        text="rewrite this sentence more warmly using a placeholder name",
        source="tmpl",
        source_type=SourceType.OTHER,
        is_pii=False,
    )
    embed.ingest([pii, public], embedder=embedder, store=store)

    only_public = embed.retrieve(
        "rewrite warmly placeholder",
        embedder=embedder,
        store=store,
        k=2,
        source_types=[SourceType.OTHER.value],
    )
    assert only_public.chunks
    assert all(c.source_type == "other" for c in only_public.chunks)
    assert only_public.pii_in_context is False

    hits_pii = embed.retrieve("rainy hike lighthouse", embedder=embedder, store=store, k=2)
    assert hits_pii.pii_in_context is True
