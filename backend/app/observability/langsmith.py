"""LangSmith wiring — EVAL HARNESS ONLY.

Prod PII traces go to Langfuse. LangSmith is used solely for offline prompt /
tone regression evals (see evals/run_evals.py). This module never enables
tracing for the running app; the eval script opts itself in explicitly.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger("wedding.langsmith")


def langsmith_configured() -> bool:
    return bool(os.environ.get("LANGSMITH_API_KEY") or os.environ.get("LANGCHAIN_API_KEY"))


def get_client():
    """A LangSmith Client (reads LANGSMITH_API_KEY/ENDPOINT from env), or None."""
    if not langsmith_configured():
        return None
    try:
        from langsmith import Client

        return Client()
    except Exception:  # noqa: BLE001
        logger.warning("LangSmith client unavailable", exc_info=True)
        return None


def enable_eval_tracing(project: str | None = None) -> None:
    """Turn tracing on for THIS process only (the eval run)."""
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    if project:
        os.environ.setdefault("LANGCHAIN_PROJECT", project)


def ensure_dataset(name: str, examples: list[dict]):
    """Create the dataset (idempotent) and populate it. examples: list of
    {"inputs": {...}, "outputs": {...}}. Returns the dataset or None."""
    client = get_client()
    if client is None:
        return None
    try:
        if client.has_dataset(dataset_name=name):
            ds = client.read_dataset(dataset_name=name)
        else:
            ds = client.create_dataset(dataset_name=name)
            client.create_examples(
                inputs=[e["inputs"] for e in examples],
                outputs=[e.get("outputs") for e in examples],
                dataset_id=ds.id,
            )
        return ds
    except Exception:  # noqa: BLE001
        logger.warning("Could not ensure LangSmith dataset %s", name, exc_info=True)
        return None
