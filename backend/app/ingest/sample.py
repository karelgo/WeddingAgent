"""Load the bundled synthetic sample memories as IngestDocs.

Used by scripts/seed.py and by the API on startup (in-memory mode) so the vow
studio has real, specific moments to surface out of the box. Everything here is
fictional but concrete — the point is to show how grounded, un-clichéd vows come
straight from the couple's own material.
"""

from __future__ import annotations

from pathlib import Path

from app.ingest import loaders
from app.ingest.loaders import IngestDoc, SourceType

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "sample_data"


def sample_documents(data_dir: str | Path | None = None) -> list[IngestDoc]:
    d = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
    docs: list[IngestDoc] = []

    milestones = d / "milestones.md"
    if milestones.exists():
        docs += loaders.load_milestones(milestones)

    memories = d / "memory_notes.md"
    if memories.exists():
        docs += loaders.load_memory_notes(memories)

    captions = d / "captions.csv"
    if captions.exists():
        docs += loaders.load_captions(captions)

    whatsapp = d / "whatsapp_export.txt"
    if whatsapp.exists():
        docs.append(loaders.load_whatsapp(whatsapp))

    letter = d / "love_letter.txt"
    if letter.exists():
        docs.append(loaders.load_text(letter, source_type=SourceType.LETTER))

    return docs
