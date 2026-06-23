"""FastAPI entrypoint for the Wedding Concierge backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_chat, routes_story
from app.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("wedding.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    # In-memory store is process-local — seed it on startup so the concierge has
    # data to answer over. pgvector persists; seed it once via scripts/seed.py.
    if s.vector_store_backend == "memory":
        try:
            from app.ingest import embed
            from app.ingest.sample import sample_documents

            n = embed.ingest(
                sample_documents(),
                embedder=embed.get_shared_embedder(),
                store=embed.get_shared_store(),
            )
            logger.info("Seeded in-memory store with %d chunks from the sample corpus.", n)
        except Exception:  # noqa: BLE001
            logger.warning("Sample seeding failed; the store starts empty.", exc_info=True)
    else:
        logger.info("vector_store_backend=%s — run scripts/seed.py to load data.", s.vector_store_backend)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Wedding Concierge API", version="0.1.0", lifespan=lifespan)

    # Dev CORS: the browser frontend calls the API directly. Tighten in prod.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(routes_chat.router)
    app.include_router(routes_story.router)
    # Vow Assistant router is mounted in Phase 7.
    try:
        from app.api import routes_vows

        app.include_router(routes_vows.router)
    except Exception:  # noqa: BLE001 — not present until Phase 7
        logger.info("Vow Assistant router not mounted yet.")

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        s = get_settings()
        return {
            "status": "ok",
            "environment": s.environment,
            "embedder_backend": s.embedder_backend,
            "vector_store_backend": s.vector_store_backend,
        }

    return app


app = create_app()
