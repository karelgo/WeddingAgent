"""PII tags and the route allow-list.

This module is the *declaration* of policy. `gateway.enforce_route` is the
*enforcement*. The invariant is simple and must never be weakened:

    a PII-tagged request may ONLY ever resolve to a local route.
"""

from __future__ import annotations

from enum import Enum


class PIITag(str, Enum):
    PII = "pii"  # guest data, relationship history, photos, chats — local ONLY
    NON_PII = "non_pii"  # generic phrasing with no personal data


# Route names — these MUST match `model_name` entries in litellm/config.yaml.
LOCAL_PII_ROUTE = "local-pii"  # local chat/completions on the DGX Spark endpoint
LOCAL_EMBED_ROUTE = "local-embeddings"  # local embeddings on the DGX Spark endpoint
CLOUD_CREATIVE_ROUTE = "cloud-creative"  # NON-PII creative phrasing only (cloud)

# Every route that lives on local infrastructure. Used as a defence-in-depth
# check so a future edit to ALLOWED_ROUTES cannot accidentally let PII out.
LOCAL_ROUTES: frozenset[str] = frozenset({LOCAL_PII_ROUTE, LOCAL_EMBED_ROUTE})

# The allow-list. PII -> local only. NON_PII -> anything.
ALLOWED_ROUTES: dict[PIITag, set[str]] = {
    PIITag.PII: {LOCAL_PII_ROUTE, LOCAL_EMBED_ROUTE},
    PIITag.NON_PII: {LOCAL_PII_ROUTE, LOCAL_EMBED_ROUTE, CLOUD_CREATIVE_ROUTE},
}
