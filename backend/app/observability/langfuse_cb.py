"""Langfuse wiring for self-hosted PROD tracing.

- `get_langfuse_handler()` returns a LangChain/LangGraph callback handler so a
  whole graph turn (supervisor -> agent -> tool -> LLM) is one trace tree.
- `litellm_metadata()` builds the metadata dict the gateway forwards to the
  LiteLLM proxy so each model call nests under the same trace.
- `record_routing_violation()` is called by the guard to log a fail-closed event
  as a Langfuse ERROR observation.

Everything here is best-effort: if Langfuse is not configured or unreachable it
degrades to no-ops and never breaks application logic (especially not the guard).
SDK imports are lazy so this module imports even without `langfuse` installed.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any, Iterable

from app.config import get_settings

logger = logging.getLogger("wedding.observability")


def _configured() -> bool:
    s = get_settings()
    return bool(s.langfuse_public_key and s.langfuse_secret_key)


@lru_cache
def get_langfuse_client():
    """Cached Langfuse client, or None if not configured / unavailable."""
    if not _configured():
        return None
    try:
        from langfuse import Langfuse

        s = get_settings()
        return Langfuse(
            public_key=s.langfuse_public_key,
            secret_key=s.langfuse_secret_key,
            host=s.langfuse_host,
        )
    except Exception:  # noqa: BLE001
        logger.warning("Langfuse client unavailable; tracing disabled", exc_info=True)
        return None


def get_langfuse_handler(**kwargs: Any):
    """A LangChain/LangGraph CallbackHandler, or None if Langfuse isn't configured."""
    if not _configured():
        return None
    try:
        from langfuse.callback import CallbackHandler  # langfuse SDK v2

        s = get_settings()
        return CallbackHandler(
            public_key=s.langfuse_public_key,
            secret_key=s.langfuse_secret_key,
            host=s.langfuse_host,
            **kwargs,
        )
    except Exception:  # noqa: BLE001
        logger.warning("Langfuse callback handler unavailable", exc_info=True)
        return None


def start_trace(
    *,
    name: str,
    session_id: str | None = None,
    user_id: str | None = None,
    input: Any = None,
    tags: Iterable[str] | None = None,
):
    """Open one Langfuse trace for a whole turn and return (trace_id, handler).

    The returned LangChain handler is bound to that trace, so graph-node spans and
    (via the same trace_id threaded into LiteLLM metadata) the LLM generations all
    nest under a single trace tree. Falls back to (uuid, None) if Langfuse is off.
    """
    import uuid

    client = get_langfuse_client()
    if client is None:
        return str(uuid.uuid4()), None
    try:
        trace = client.trace(
            name=name, session_id=session_id, user_id=user_id, input=input,
            tags=list(tags) if tags else None,
        )
        return trace.id, trace.get_langchain_handler()
    except Exception:  # noqa: BLE001
        logger.warning("Could not start Langfuse trace", exc_info=True)
        return str(uuid.uuid4()), None


def flush() -> None:
    """Flush pending Langfuse events (call at the end of a turn)."""
    client = get_langfuse_client()
    if client is not None:
        try:
            client.flush()
        except Exception:  # noqa: BLE001
            pass


def litellm_metadata(
    *,
    trace_id: str | None = None,
    name: str | None = None,
    session_id: str | None = None,
    user_id: str | None = None,
    tags: Iterable[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Metadata the LiteLLM proxy forwards to Langfuse so calls join one trace."""
    md: dict[str, Any] = {}
    if trace_id:
        md["trace_id"] = trace_id
        # Attach to the turn's existing trace rather than creating a new one.
        md["existing_trace_id"] = trace_id
    if name:
        md["generation_name"] = name
    if session_id:
        md["session_id"] = session_id
    if user_id:
        md["trace_user_id"] = user_id
    if tags:
        md["tags"] = list(tags)
    if extra:
        md.update(extra)
    return md


def record_routing_violation(*, tag: str, route: str, allowed: list[str]) -> None:
    """Log a fail-closed PII routing violation as a Langfuse ERROR observation."""
    client = get_langfuse_client()
    if client is None:
        return
    try:
        trace = client.trace(
            name="pii_routing_violation",
            tags=["pii-violation", "guard", "fail-closed"],
            metadata={"tag": tag, "route": route, "allowed": allowed},
        )
        trace.event(
            name="pii_routing_violation",
            level="ERROR",
            status_message=f"Blocked tag={tag} route={route} — fail closed, no model called",
            metadata={"tag": tag, "route": route, "allowed": allowed},
        )
        client.flush()
    except Exception:  # noqa: BLE001
        logger.debug("Could not record routing violation to Langfuse", exc_info=True)
