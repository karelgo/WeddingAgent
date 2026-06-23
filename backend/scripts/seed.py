"""Seed the configured vector store with the sample corpus (Phase 4 smoke test).

    python backend/scripts/seed.py

With VECTOR_STORE_BACKEND=pgvector this persists into Postgres. Then try:

    python backend/scripts/seed.py --query "when is the final venue payment due"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.ingest import embed  # noqa: E402
from app.ingest.sample import sample_documents  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", default=None, help="Run a retrieval after seeding.")
    args = ap.parse_args()

    s = get_settings()
    store = embed.get_vector_store()
    embedder = embed.get_embedder()
    docs = sample_documents()
    n = embed.ingest(docs, embedder=embedder, store=store)
    print(
        f"ingested {n} chunks from {len(docs)} documents "
        f"(embedder={s.embedder_backend}, store={s.vector_store_backend})"
    )

    if args.query:
        res = embed.retrieve(args.query, embedder=embedder, store=store, k=3)
        print(f"\nquery: {args.query}")
        print(f"pii_in_context: {res.pii_in_context}")
        for c, score in zip(res.chunks, res.scores):
            print(f"  [{score:.3f}] ({c.source_type}) {c.source}: {c.text[:90]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
