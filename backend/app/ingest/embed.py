"""Chunk + embed the couple's documents into a vector store, and retrieve.

Pluggable so the critical logic (chunking, PII propagation, ranking) is testable
offline:

  Embedder:     HashingEmbedder (deterministic, offline) | LocalLiteLLMEmbedder
  VectorStore:  InMemoryVectorStore                       | PgVectorStore

`retrieve()` returns a RetrievalResult whose `pii_in_context` is True iff any
retrieved chunk is PII — this is what forces the local route downstream.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Iterable, Protocol, runtime_checkable

from app.config import get_settings
from app.ingest.loaders import IngestDoc
from app.llm.tags import LOCAL_EMBED_ROUTE, PIITag

_NAMESPACE = uuid.UUID("a3c9f0e2-1b6d-4c8a-9e7f-0d2b4a6c8e10")


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    source_type: str
    is_pii: bool
    metadata: dict[str, Any] = field(default_factory=dict)
    embedding: list[float] | None = None


@dataclass
class RetrievalResult:
    query: str
    chunks: list[Chunk]
    scores: list[float]
    pii_in_context: bool

    def context_text(self) -> str:
        return "\n\n".join(f"[{c.source}] {c.text}" for c in self.chunks)

    def sources(self) -> list[dict[str, Any]]:
        return [
            {"source": c.source, "source_type": c.source_type, "snippet": c.text, "score": s}
            for c, s in zip(self.chunks, self.scores)
        ]


# ---------------------------------------------------------------------------
# Embedders
# ---------------------------------------------------------------------------
@runtime_checkable
class Embedder(Protocol):
    @property
    def dimension(self) -> int: ...
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class HashingEmbedder:
    """Deterministic, offline signed-hashing bag-of-words embedder.

    Not semantic, but stable and lexical: identical text embeds identically and
    shared tokens raise cosine similarity. Ideal for tests and local dev with no
    model server. PII never leaves the process (pure local computation).
    """

    def __init__(self, dim: int = 768) -> None:
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        import numpy as np

        out: list[list[float]] = []
        for text in texts:
            vec = np.zeros(self._dim, dtype="float32")
            for token in re.findall(r"[a-z0-9']+", text.lower()):
                h = int(hashlib.md5(token.encode()).hexdigest(), 16)
                vec[h % self._dim] += 1.0 if (h >> 8) & 1 else -1.0
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec = vec / norm
            out.append(vec.tolist())
        return out

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


class LocalLiteLLMEmbedder:
    """Real embeddings via the guarded gateway on the LOCAL route.

    Always tagged PII -> always local. Embedding the couple's content never
    touches a cloud provider.
    """

    def __init__(self, dim: int, route: str = LOCAL_EMBED_ROUTE) -> None:
        self._dim = dim
        self.route = route

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        from app.llm import gateway

        return gateway.embed(list(texts), tag=PIITag.PII, route=self.route)

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


def get_embedder() -> Embedder:
    s = get_settings()
    if s.embedder_backend == "litellm":
        return LocalLiteLLMEmbedder(s.embed_dim)
    return HashingEmbedder(s.embed_dim)


# ---------------------------------------------------------------------------
# Vector stores
# ---------------------------------------------------------------------------
@runtime_checkable
class VectorStore(Protocol):
    def add(self, chunks: list[Chunk]) -> None: ...
    def similarity_search(
        self, query_vec: list[float], k: int = 5, source_types: Iterable[str] | None = None
    ) -> list[tuple[Chunk, float]]: ...
    def size(self) -> int: ...


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vecs = None  # numpy array

    def add(self, chunks: list[Chunk]) -> None:
        import numpy as np

        vecs = np.asarray([c.embedding for c in chunks], dtype="float32")
        self._vecs = vecs if self._vecs is None else np.vstack([self._vecs, vecs])
        self._chunks.extend(chunks)

    def size(self) -> int:
        return len(self._chunks)

    def similarity_search(self, query_vec, k=5, source_types=None):
        import numpy as np

        if not self._chunks:
            return []
        mat = np.asarray(self._vecs, dtype="float32")
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        mat = mat / norms
        q = np.asarray(query_vec, dtype="float32")
        q = q / (np.linalg.norm(q) or 1.0)
        sims = mat @ q
        allowed = set(source_types) if source_types else None
        ranked: list[tuple[Chunk, float]] = []
        for i in np.argsort(-sims):
            chunk = self._chunks[int(i)]
            if allowed is not None and chunk.source_type not in allowed:
                continue
            ranked.append((chunk, float(sims[int(i)])))
            if len(ranked) >= k:
                break
        return ranked


class PgVectorStore:
    """pgvector-backed store (used at runtime in Docker)."""

    def __init__(self, dsn: str, dim: int, table: str = "chunks") -> None:
        self.dsn = _to_psycopg_dsn(dsn)
        self.dim = dim
        self.table = table
        self._ensured = False

    def _connect(self):
        import psycopg
        from pgvector.psycopg import register_vector

        conn = psycopg.connect(self.dsn)
        register_vector(conn)
        return conn

    def size(self) -> int:
        try:
            if not self._ensured:
                self.ensure_schema()
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT count(*) FROM {self.table}")
                return int(cur.fetchone()[0])
        except Exception:  # noqa: BLE001 — best-effort count
            return 0

    def ensure_schema(self) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.table} (
                    id          text PRIMARY KEY,
                    text        text NOT NULL,
                    source      text,
                    source_type text,
                    is_pii      boolean NOT NULL DEFAULT true,
                    metadata    jsonb,
                    embedding   vector({self.dim})
                )
                """
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS {self.table}_embedding_idx "
                f"ON {self.table} USING hnsw (embedding vector_cosine_ops)"
            )
            conn.commit()
        self._ensured = True

    def add(self, chunks: list[Chunk]) -> None:
        import json

        import numpy as np

        if not self._ensured:
            self.ensure_schema()
        with self._connect() as conn, conn.cursor() as cur:
            for c in chunks:
                cur.execute(
                    f"""
                    INSERT INTO {self.table} (id, text, source, source_type, is_pii, metadata, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        text = EXCLUDED.text, embedding = EXCLUDED.embedding,
                        metadata = EXCLUDED.metadata, is_pii = EXCLUDED.is_pii
                    """,
                    (
                        c.id,
                        c.text,
                        c.source,
                        c.source_type,
                        c.is_pii,
                        json.dumps(c.metadata),
                        np.asarray(c.embedding, dtype="float32"),
                    ),
                )
            conn.commit()

    def similarity_search(self, query_vec, k=5, source_types=None):
        import numpy as np

        if not self._ensured:
            self.ensure_schema()
        qv = np.asarray(query_vec, dtype="float32")
        where = ""
        params: list[Any] = [qv]
        if source_types:
            where = "WHERE source_type = ANY(%s)"
            params.append(list(source_types))
        params += [qv, k]
        sql = (
            f"SELECT id, text, source, source_type, is_pii, metadata, "
            f"1 - (embedding <=> %s) AS score FROM {self.table} {where} "
            f"ORDER BY embedding <=> %s LIMIT %s"
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        out: list[tuple[Chunk, float]] = []
        for cid, text, source, stype, is_pii, metadata, score in rows:
            out.append(
                (
                    Chunk(
                        id=cid,
                        text=text,
                        source=source,
                        source_type=stype,
                        is_pii=is_pii,
                        metadata=metadata or {},
                    ),
                    float(score),
                )
            )
        return out


def _to_psycopg_dsn(url: str) -> str:
    """Strip a SQLAlchemy-style driver suffix so raw psycopg can connect."""
    return url.replace("postgresql+psycopg://", "postgresql://").replace(
        "postgresql+psycopg2://", "postgresql://"
    )


def get_vector_store() -> VectorStore:
    s = get_settings()
    if s.vector_store_backend == "pgvector":
        return PgVectorStore(s.database_url, s.embed_dim)
    return InMemoryVectorStore()


@lru_cache
def get_shared_store() -> VectorStore:
    """Process-wide store singleton so an in-memory store keeps seeded data
    across requests. (pgvector is stateless, so the singleton is harmless.)"""
    return get_vector_store()


@lru_cache
def get_shared_embedder() -> Embedder:
    return get_embedder()


# ---------------------------------------------------------------------------
# Chunking + ingest + retrieve
# ---------------------------------------------------------------------------
def _splitter(chunk_size: int = 800, chunk_overlap: int = 120):
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def chunk_documents(docs: Iterable[IngestDoc], *, chunk_size: int = 800, chunk_overlap: int = 120) -> list[Chunk]:
    splitter = _splitter(chunk_size, chunk_overlap)
    chunks: list[Chunk] = []
    for doc in docs:
        pieces = splitter.split_text(doc.text) if doc.text.strip() else []
        for i, piece in enumerate(pieces):
            cid = str(uuid.uuid5(_NAMESPACE, f"{doc.source}::{i}"))
            chunks.append(
                Chunk(
                    id=cid,
                    text=piece,
                    source=doc.source,
                    source_type=doc.source_type.value,
                    is_pii=doc.is_pii,  # PII flag propagates from doc to chunk
                    metadata={**doc.metadata, "chunk_index": i},
                )
            )
    return chunks


def ingest(
    docs: Iterable[IngestDoc],
    *,
    embedder: Embedder | None = None,
    store: VectorStore | None = None,
) -> int:
    """Chunk, embed, and store the documents. Returns the number of chunks."""
    embedder = embedder or get_embedder()
    store = store or get_vector_store()
    chunks = chunk_documents(docs)
    if not chunks:
        return 0
    vectors = embedder.embed_texts([c.text for c in chunks])
    for chunk, vector in zip(chunks, vectors):
        chunk.embedding = vector
    store.add(chunks)
    return len(chunks)


def retrieve(
    query: str,
    *,
    embedder: Embedder | None = None,
    store: VectorStore | None = None,
    k: int = 5,
    source_types: Iterable[str] | None = None,
) -> RetrievalResult:
    """Retrieve top-k chunks. `pii_in_context` is True iff any chunk is PII."""
    embedder = embedder or get_embedder()
    store = store or get_vector_store()
    query_vec = embedder.embed_query(query)
    hits = store.similarity_search(query_vec, k=k, source_types=source_types)
    chunks = [c for c, _ in hits]
    scores = [s for _, s in hits]
    pii_in_context = any(c.is_pii for c in chunks)
    return RetrievalResult(query=query, chunks=chunks, scores=scores, pii_in_context=pii_in_context)
