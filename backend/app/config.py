"""Application settings, read from the environment only (no secrets in code)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: str = "local"
    app_name: str = "Vow Atelier"

    # LiteLLM proxy (the only outbound LLM transport).
    litellm_base_url: str = "http://localhost:4000"
    litellm_master_key: str = "sk-master-changeme"

    # Langfuse (self-hosted prod tracing).
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"

    # Model names — these are the *route* targets defined in litellm/config.yaml,
    # not raw provider model ids. The guard routes by tag; LiteLLM resolves the
    # route to a concrete provider model.
    dgx_spark_model: str = "local-model"
    dgx_spark_embed_model: str = "local-embed"
    anthropic_creative_model: str = "claude-sonnet-4-6"
    openai_creative_model: str = "gpt-4o-mini"

    # Vector store.
    database_url: str = "postgresql+psycopg://vows:vows@localhost:5432/vows"
    embed_dim: int = 768

    # Pluggable backends. Defaults are offline-safe (no external services), so
    # tests and local dev work with no infra. Docker overrides to the real ones.
    #   embedder_backend:     "hashing" (deterministic, offline) | "litellm" (local route)
    #   vector_store_backend: "memory" | "pgvector"
    embedder_backend: str = "hashing"
    vector_store_backend: str = "memory"

    # Behaviour.
    request_timeout: float = 60.0

    # The couple (personalises copy; never sent to a cloud route).
    partner_a: str = "You"
    partner_b: str = "Your partner"

    # The ceremony. `ceremony_date` drives a gentle countdown; `ceremony_style`
    # tunes default inspiration (see app/modules/library.py).
    ceremony_date: str = "2026-08-22"
    ceremony_style: str = "modern-personal"

    # Spoken-word pace (words per minute) used to estimate vow reading time.
    # ~105 wpm is a natural, emotional delivery pace — slower than silent reading.
    speaking_wpm: int = 105


@lru_cache
def get_settings() -> Settings:
    return Settings()
