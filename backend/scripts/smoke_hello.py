"""Phase 3 smoke test: a traced 'hello' round-trip through the guarded gateway.

Requires the stack up (`docker compose up`) plus a reachable DGX Spark endpoint
for the local route. The call appears in Langfuse (http://localhost:3000) under
the trace name 'smoke-hello'.

    python backend/scripts/smoke_hello.py                 # local-pii (default)
    python backend/scripts/smoke_hello.py --route cloud-creative
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

# Make `app` importable when run directly as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm import gateway  # noqa: E402
from app.llm.tags import CLOUD_CREATIVE_ROUTE, LOCAL_PII_ROUTE, PIITag  # noqa: E402
from app.observability.langfuse_cb import litellm_metadata  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Traced hello round-trip.")
    ap.add_argument("--route", default=LOCAL_PII_ROUTE)
    ap.add_argument(
        "--prompt",
        default="Say hello to the happy couple in one short, warm sentence.",
    )
    args = ap.parse_args()

    # local* routes carry the PII tag (forced local); cloud uses NON_PII.
    tag = PIITag.PII if args.route.startswith("local") else PIITag.NON_PII
    trace_id = str(uuid.uuid4())
    metadata = litellm_metadata(trace_id=trace_id, name="smoke-hello", tags=["smoke", "phase3"])

    try:
        resp = gateway.complete(
            args.prompt,
            tag=tag,
            route=args.route,
            max_tokens=64,
            temperature=0.3,
            metadata=metadata,
        )
    except gateway.PIIRoutingError as e:
        print(f"GUARD BLOCKED (as designed): {e}")
        return 2

    print(f"route : {resp.route}")
    print(f"tag   : {resp.tag}")
    print(f"text  : {resp.text}")
    print(f"trace : {trace_id}  -> see Langfuse at $LANGFUSE_HOST")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
