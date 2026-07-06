"""Shared agent helpers: route selection (PII -> local) and LLM phrasing.

`phrase()` turns computed facts into natural language via the guarded gateway. It
ALWAYS selects the route the PII policy demands; if the model is unreachable
(e.g. offline dev / tests) it returns a deterministic fallback so the graph still
produces an answer. A real routing violation (PIIRoutingError) is never
swallowed.
"""

from __future__ import annotations

from app.llm import gateway
from app.llm.tags import LOCAL_PII_ROUTE, PIITag
from app.observability.langfuse_cb import litellm_metadata


def route_for(pii_in_context: bool) -> tuple[PIITag, str]:
    """Vow work always stays local. The tag reflects PII presence; the route is
    local either way (the cloud route is reserved for the inspiration library's
    generic, de-identified phrasing only — see modules/library.py)."""
    tag = PIITag.PII if pii_in_context else PIITag.NON_PII
    return tag, LOCAL_PII_ROUTE


def phrase(
    prompt: str,
    *,
    pii_in_context: bool,
    system: str | None = None,
    fallback: str,
    trace_id: str | None = None,
    name: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 700,
) -> tuple[str, str]:
    """Return (text, route_used). Falls back to `fallback` if the model errors."""
    tag, route = route_for(pii_in_context)
    try:
        resp = gateway.complete(
            prompt,
            tag=tag,
            route=route,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            metadata=litellm_metadata(trace_id=trace_id, name=name),
        )
        text = (resp.text or "").strip()
        return (text or fallback), route
    except gateway.PIIRoutingError:
        raise  # a real policy violation must surface, never be hidden
    except Exception:  # noqa: BLE001 — model/proxy unreachable: degrade gracefully
        return fallback, route


GROUNDING_RULE = (
    "Answer ONLY from the provided context and figures. If something isn't there, "
    "say so plainly. Be concise and concrete. Do not invent names, dates, or amounts."
)
