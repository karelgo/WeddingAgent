# LiteLLM proxy

LiteLLM is the **transport** for every model call. It is **not** the PII policy.

> **The policy lives in the application:** `backend/app/llm/gateway.py`. Every
> model call goes through `enforce_route(tag, route)`, which fails closed before
> any request leaves the process. By the time a request reaches the
> `cloud-creative` route in this proxy, the guard has already proven it carries
> no PII. **`cloud-creative` must never receive PII.**

## Routes (`config.yaml`)

| `model_name`            | Where it goes                    | PII allowed? |
| ----------------------- | -------------------------------- | ------------ |
| `local-pii`             | local model chat (OpenAI-compat)    | ✅ yes (local) |
| `local-embeddings`      | local model embeddings             | ✅ yes (local) |
| `cloud-creative`        | Anthropic (primary)              | ❌ NEVER      |
| `cloud-creative-openai` | OpenAI (fallback for the above)  | ❌ NEVER      |

The app only ever requests `local-pii`, `local-embeddings`, or `cloud-creative`.
`cloud-creative-openai` is reached **only** through the `fallbacks` rule, so it
inherits the same NON-PII guarantee; the guard's allow-list does not contain it,
so it cannot be requested directly.

## Env substitution & provider prefixes

LiteLLM substitutes a field whose value is exactly `os.environ/VAR`. It does not
substitute *inside* a string, so the provider prefix must live in the env value:

```
DGX_SPARK_MODEL=openai/Qwen2.5-14B-Instruct     # openai/ = OpenAI-compatible handler
ANTHROPIC_CREATIVE_MODEL=anthropic/claude-sonnet-4-6
OPENAI_CREATIVE_MODEL=openai/gpt-4o-mini
```

The `openai/` prefix plus `api_base` is the canonical way to point LiteLLM at a
custom OpenAI-compatible server (your local model server (e.g. a vLLM endpoint)).

## Tracing

`success_callback` / `failure_callback` send every call to the self-hosted
**Langfuse** (keys + host injected via env). Cost and latency per route show up
there. The application threads a `metadata.trace_id` through each call so a whole
LangGraph turn nests under one Langfuse trace.

## Smoke test (after `docker compose up`)

```bash
# List models the proxy is serving:
curl -s http://localhost:4000/v1/models -H "Authorization: Bearer $LITELLM_MASTER_KEY" | jq

# A traced hello on the LOCAL route (requires the local model endpoint to be up):
python backend/scripts/smoke_hello.py
```

The hello round-trip should appear in Langfuse at http://localhost:3000.
