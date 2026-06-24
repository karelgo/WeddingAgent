"""Retrieval tool over the couple's ingested documents.

Uses the process-wide shared store/embedder so seeded data is visible. Every
result carries `pii_in_context`, which the agents use to force the local route.
"""

from __future__ import annotations

import logging
from typing import Iterable

from app.ingest import embed
from app.ingest.embed import RetrievalResult

logger = logging.getLogger("wedding.rag")


def rag_search(
    query: str,
    *,
    source_types: Iterable[str] | None = None,
    k: int = 5,
) -> RetrievalResult:
    """Retrieve over the couple's docs. Degrades to an empty result if the
    embedding endpoint / store is unavailable, so the concierge stays up."""
    try:
        return embed.retrieve(
            query,
            embedder=embed.get_shared_embedder(),
            store=embed.get_shared_store(),
            k=k,
            source_types=source_types,
        )
    except Exception:  # noqa: BLE001 — retrieval is best-effort for resilience
        logger.warning("rag_search failed; returning empty result", exc_info=True)
        return RetrievalResult(query=query, chunks=[], scores=[], pii_in_context=False)


def make_rag_tool():
    """A LangChain tool wrapper (for agents that prefer tool-calling)."""
    from langchain_core.tools import tool

    @tool("rag_search", return_direct=False)
    def _rag_search(query: str) -> str:
        """Search the couple's documents (contracts, emails, guest list, budget,
        relationship corpus) and return the most relevant snippets with sources."""
        return rag_search(query).context_text()

    return _rag_search
