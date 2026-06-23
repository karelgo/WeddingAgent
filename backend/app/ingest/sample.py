"""Load the bundled synthetic sample corpus as IngestDocs.

Used by scripts/seed.py and by the API on startup (in-memory mode) so the
concierge has data to answer over out of the box.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from app.ingest import loaders
from app.ingest.loaders import BudgetItem, Guest, IngestDoc, SourceType

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "sample_data"


def sample_documents(data_dir: str | Path | None = None) -> list[IngestDoc]:
    d = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
    docs: list[IngestDoc] = []

    contract = d / "contract_sunset_terrace.txt"
    if contract.exists():
        docs.append(loaders.load_text(contract, source_type=SourceType.CONTRACT))

    guests = d / "guests.csv"
    if guests.exists():
        docs += loaders.load_guests(guests)[1]

    budget = d / "budget.csv"
    if budget.exists():
        docs += loaders.load_budget(budget)[1]

    milestones = d / "milestones.md"
    if milestones.exists():
        docs += loaders.load_milestones(milestones)

    whatsapp = d / "whatsapp_export.txt"
    if whatsapp.exists():
        docs.append(loaders.load_whatsapp(whatsapp))

    captions = d / "captions.csv"
    if captions.exists():
        docs += loaders.load_captions(captions)

    return docs


@lru_cache
def sample_guests() -> list[Guest]:
    """Structured guest list for the guest/seating tools (replace with DB/upload)."""
    path = DEFAULT_DATA_DIR / "guests.csv"
    return loaders.load_guests(path)[0] if path.exists() else []


@lru_cache
def sample_budget() -> list[BudgetItem]:
    """Structured budget for the budget agent (replace with DB/upload)."""
    path = DEFAULT_DATA_DIR / "budget.csv"
    return loaders.load_budget(path)[0] if path.exists() else []
