"""The LLM gateway — the ONE place any model is ever called.

Design for fail-closed PII safety:

1. `enforce_route(tag, route)` is the policy. If the route is not allowed for the
   tag it raises `PIIRoutingError` *before any model is touched* and logs an
   error span to Langfuse. PII aimed at a cloud route always fails here.

2. "No bypass" is structural, not a convention. `enforce_route` stamps a
   one-shot authorization into a `ContextVar`; the model-invocation seam
   (`_invoke_completion` / `_invoke_embedding`) consumes it and raises
   `GuardBypassError` if it is missing or mismatched. So any future code path
   that reaches a model without first calling the guard fails closed.

3. The only public entry points are `complete` and `embed`. Both enforce.
"""

from __future__ import annotations

import contextvars
import logging
from dataclasses import dataclass, field
from typing import Any

from app.config import get_settings
from app.llm.tags import ALLOWED_ROUTES, LOCAL_ROUTES, PIITag

logger = logging.getLogger("wedding.gateway")

__all__ = [
    "complete",
    "embed",
    "enforce_route",
    "PIIRoutingError",
    "GuardBypassError",
    "LLMResponse",
]


class PIIRoutingError(RuntimeError):
    """A tagged request was pointed at a route it may not use. Fail closed."""


class GuardBypassError(RuntimeError):
    """The model seam was reached without passing the guard. A bug — fail closed."""


# One-shot authorization stamped by enforce_route() and consumed by the
# invocation seam. ContextVar keeps it correct under async / threaded concurrency.
_authorized_route: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "wedding_authorized_route", default=None
)


@dataclass
class LLMResponse:
    text: str
    route: str
    tag: str
    raw: Any = field(default=None, repr=False)


# ---------------------------------------------------------------------------
# Policy
# ---------------------------------------------------------------------------
def enforce_route(tag: PIITag | str, route: str) -> str:
    """Return `route` iff it is allowed for `tag`; otherwise fail closed.

    Raises:
        ValueError: the tag value is unknown.
        PIIRoutingError: the route is not allowed for the tag (no model called).
    """
    tag = PIITag(tag)  # normalise str -> enum; unknown value raises ValueError
    allowed = ALLOWED_ROUTES.get(tag, set())

    if route not in allowed:
        _log_violation(tag, route, allowed)
        raise PIIRoutingError(
            f"Route {route!r} is not allowed for tag {tag.value!r}. "
            f"Allowed: {sorted(allowed)}. Refusing to call any model (fail closed)."
        )

    # Defence in depth: PII must NEVER resolve to a non-local route, even if
    # ALLOWED_ROUTES is later edited incorrectly.
    if tag is PIITag.PII and route not in LOCAL_ROUTES:
        _log_violation(tag, route, allowed)
        raise PIIRoutingError(
            f"PII route {route!r} is not local. Refusing to call any model (fail closed)."
        )

    _authorized_route.set(route)
    return route


def _consume_authorization(route: str) -> None:
    """Verify enforce_route authorized exactly THIS route, then clear it."""
    authorized = _authorized_route.get()
    _authorized_route.set(None)  # one-shot — cannot be replayed
    if authorized != route:
        raise GuardBypassError(
            "Model invocation reached without passing enforce_route() for route "
            f"{route!r} (authorized={authorized!r}). Every path to a model must "
            "go through the PII guard."
        )


# ---------------------------------------------------------------------------
# Public entry points — both enforce before doing anything else
# ---------------------------------------------------------------------------
def complete(
    prompt: str | list[dict[str, str]],
    *,
    tag: PIITag | str,
    route: str,
    system: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 1024,
    metadata: dict[str, Any] | None = None,
    **kwargs: Any,
) -> LLMResponse:
    """Chat completion through the guarded gateway."""
    enforce_route(tag, route)
    messages = _to_messages(prompt, system)
    raw = _invoke_completion(
        route=route,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        metadata=metadata or {},
        **kwargs,
    )
    return LLMResponse(text=_extract_text(raw), route=route, tag=PIITag(tag).value, raw=raw)


def embed(
    texts: str | list[str],
    *,
    tag: PIITag | str,
    route: str,
    metadata: dict[str, Any] | None = None,
    **kwargs: Any,
) -> list[list[float]]:
    """Embeddings through the guarded gateway."""
    enforce_route(tag, route)
    if isinstance(texts, str):
        texts = [texts]
    raw = _invoke_embedding(route=route, inputs=list(texts), metadata=metadata or {}, **kwargs)
    return _extract_embeddings(raw)


# ---------------------------------------------------------------------------
# Guarded invocation seam — consumes the one-shot authorization, then calls
# the (patchable) network functions below.
# ---------------------------------------------------------------------------
def _invoke_completion(*, route: str, messages, temperature, max_tokens, metadata, **kwargs):
    _consume_authorization(route)
    return _litellm_completion(
        route=route,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        metadata=metadata,
        **kwargs,
    )


def _invoke_embedding(*, route: str, inputs, metadata, **kwargs):
    _consume_authorization(route)
    return _litellm_embedding(route=route, inputs=inputs, metadata=metadata, **kwargs)


# ---------------------------------------------------------------------------
# Network functions — the actual calls to the LiteLLM proxy. Tests patch these
# so nothing here ever touches a model.
# ---------------------------------------------------------------------------
def _litellm_completion(*, route, messages, temperature, max_tokens, metadata, **kwargs):
    client = _proxy_client()
    return client.chat.completions.create(
        model=route,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        extra_body={"metadata": metadata},
        **kwargs,
    )


def _litellm_embedding(*, route, inputs, metadata, **kwargs):
    client = _proxy_client()
    return client.embeddings.create(
        model=route,
        input=inputs,
        extra_body={"metadata": metadata},
        **kwargs,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_client_singleton: Any = None


def _proxy_client():
    """An OpenAI-compatible client pointed at the LiteLLM proxy.

    LiteLLM is the transport; routing, cost tracking, and Langfuse callbacks all
    happen proxy-side. Imported lazily so importing this module needs no SDK.
    """
    global _client_singleton
    if _client_singleton is None:
        from openai import OpenAI

        s = get_settings()
        _client_singleton = OpenAI(
            base_url=s.litellm_base_url,
            api_key=s.litellm_master_key,
            timeout=s.request_timeout,
        )
    return _client_singleton


def _log_violation(tag: PIITag, route: str, allowed: set[str]) -> None:
    """Best-effort: record the violation to Langfuse as an error span.

    Observability must never be able to break (or unblock) the guard, so all
    failures here are swallowed. The local log line always happens.
    """
    logger.error(
        "PII routing violation: tag=%s route=%s allowed=%s",
        tag.value,
        route,
        sorted(allowed),
    )
    try:
        from app.observability.langfuse_cb import record_routing_violation

        record_routing_violation(tag=tag.value, route=route, allowed=sorted(allowed))
    except Exception:  # noqa: BLE001 — never let observability affect the guard
        logger.debug("Langfuse violation logging unavailable", exc_info=True)


def _to_messages(prompt: str | list[dict[str, str]], system: str | None) -> list[dict[str, str]]:
    if isinstance(prompt, str):
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return messages
    if system and not any(m.get("role") == "system" for m in prompt):
        return [{"role": "system", "content": system}, *prompt]
    return list(prompt)


def _extract_text(raw: Any) -> str:
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    try:
        return raw.choices[0].message.content or ""
    except (AttributeError, IndexError, KeyError, TypeError):
        pass
    if isinstance(raw, dict):
        try:
            return raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            pass
    return str(raw)


def _extract_embeddings(raw: Any) -> list[list[float]]:
    if raw is None:
        return []
    # Passthrough: already a list of vectors.
    if isinstance(raw, list) and (not raw or isinstance(raw[0], (list, tuple))):
        return [list(v) for v in raw]
    data = getattr(raw, "data", None)
    if data is None and isinstance(raw, dict):
        data = raw.get("data")
    if data is not None:
        out: list[list[float]] = []
        for item in data:
            emb = getattr(item, "embedding", None)
            if emb is None and isinstance(item, dict):
                emb = item.get("embedding")
            out.append(list(emb))
        return out
    raise ValueError(f"Unrecognised embedding response shape: {type(raw)!r}")
