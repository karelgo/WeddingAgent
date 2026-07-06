"""FastAPI entrypoint for the Vow Atelier backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    routes_balance,
    routes_copilot,
    routes_critique,
    routes_delivery,
    routes_interview,
    routes_library,
    routes_memories,
    routes_vows,
)
from app.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vows.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    # In-memory store is process-local — seed it on startup so the studio has
    # sample memories to surface. pgvector persists; seed it via scripts/seed.py.
    if s.vector_store_backend == "memory":
        try:
            from app.ingest import embed
            from app.ingest.sample import sample_documents

            n = embed.ingest(
                sample_documents(),
                embedder=embed.get_shared_embedder(),
                store=embed.get_shared_store(),
            )
            logger.info("Seeded in-memory store with %d chunks of sample memories.", n)
        except Exception:  # noqa: BLE001
            logger.warning("Sample seeding failed; the store starts empty.", exc_info=True)
    else:
        logger.info("vector_store_backend=%s — run scripts/seed.py to load memories.", s.vector_store_backend)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title=f"{s.app_name} API", version="1.0.0", lifespan=lifespan)

    # Dev CORS: the browser frontend calls the API directly. Tighten in prod.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for module in (
        routes_copilot, routes_vows, routes_interview, routes_critique,
        routes_balance, routes_delivery, routes_library, routes_memories,
    ):
        app.include_router(module.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        s = get_settings()
        return {
            "status": "ok",
            "app": s.app_name,
            "environment": s.environment,
            "embedder_backend": s.embedder_backend,
            "vector_store_backend": s.vector_store_backend,
        }

    @app.get("/", tags=["meta"])
    def root() -> dict:
        s = get_settings()
        return {
            "app": s.app_name,
            "tagline": "Write wedding vows that sound like you.",
            "surfaces": ["copilot", "vows", "interview", "critique", "balance", "delivery", "library", "memories"],
        }

    return app


app = create_app()
