"""Memories API — add the raw material (notes, letters, chat lines) the studio
grounds vows in. Ingested into the same local vector store the writer retrieves
from; always flagged PII, embedded on the local route (or the offline hashing
embedder). Nothing here goes to a cloud provider.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.ingest import embed
from app.ingest.loaders import IngestDoc, SourceType

router = APIRouter(prefix="/memories", tags=["memories"])

_KINDS = {s.value: s for s in SourceType}


class MemoryIn(BaseModel):
    text: str
    kind: str = "memory"  # memory | milestone | caption | chat | letter | interview
    source: str | None = None


class MemoriesIn(BaseModel):
    notes: list[str]
    kind: str = "memory"


def _ingest(docs: list[IngestDoc]) -> int:
    return embed.ingest(docs, embedder=embed.get_shared_embedder(), store=embed.get_shared_store())


@router.post("/add")
def add_memory(body: MemoryIn) -> dict:
    stype = _KINDS.get(body.kind, SourceType.MEMORY)
    doc = IngestDoc(
        text=body.text.strip(),
        source=body.source or f"{stype.value}:added",
        source_type=stype,
        is_pii=True,
    )
    added = _ingest([doc]) if doc.text else 0
    return {"added_chunks": added, "kind": stype.value, "total": embed.get_shared_store().size()}


@router.post("/bulk")
def add_memories(body: MemoriesIn) -> dict:
    stype = _KINDS.get(body.kind, SourceType.MEMORY)
    docs = [
        IngestDoc(text=n.strip(), source=f"{stype.value}:added:{i}", source_type=stype, is_pii=True)
        for i, n in enumerate(body.notes)
        if n.strip()
    ]
    added = _ingest(docs) if docs else 0
    return {"added_chunks": added, "kind": stype.value, "total": embed.get_shared_store().size()}


@router.get("/count")
def count() -> dict:
    return {"total": embed.get_shared_store().size()}
