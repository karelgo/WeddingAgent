# Wedding Concierge

A self-hosted, **EU-data-resident** multi-agent wedding planning + keepsake
platform. Two faces:

1. **Operational** — a LangGraph supervisor orchestrating specialist agents
   (logistics, budget, guest) over the couple's own documents.
2. **Sentimental** — two surprise modules:
   - **Story of Us** — an LLM-generated, human-edited relationship narrative +
     a guest quiz, revealed at the reception.
   - **Vow Assistant** — a private, retrieval-grounded tool that resurfaces
     forgotten shared moments and helps draft heartfelt, *non-AI-sounding* vows.

> **The compliance core:** all guest PII, relationship history, photos, and
> message exports stay on local infrastructure (a DGX Spark serving an
> OpenAI-compatible endpoint). They are *only* processed by the local model.
> They **never** reach a cloud provider — enforced in code (see
> [The PII guard](#the-pii-guard)), not by convention.

## Quickstart

```bash
cp .env.example .env          # then fill in keys; defaults boot a working dev stack
docker compose up --build     # one command brings up the whole local stack
```

| Service        | URL                     | Notes                              |
| -------------- | ----------------------- | ---------------------------------- |
| Frontend       | http://localhost:3001   | concierge dashboard, story, vows   |
| Backend (API)  | http://localhost:8000   | FastAPI; `/docs` for OpenAPI       |
| Langfuse       | http://localhost:3000   | self-hosted prod tracing           |
| LiteLLM        | http://localhost:4000   | LLM gateway / routing / cost       |
| Postgres       | localhost:5432          | pgvector + the `langfuse` database |

The **DGX Spark** inference endpoint is external (referenced by
`DGX_SPARK_BASE_URL`). On the same machine, point it at a local vLLM server via
`http://host.docker.internal:8000/v1`.

## The PII guard

`backend/app/llm/tags.py` declares two tags and the only routes each may use:

```
PII      -> { local-pii }                    # local ONLY
NON_PII  -> { local-pii, cloud-creative }
```

`backend/app/llm/gateway.py` is the single way into any model. Every entry point
calls `enforce_route(tag, route)` **before** any model is touched. A PII-tagged
request aimed at a cloud route raises `PIIRoutingError`, logs an error span to
Langfuse, and **fails closed** — no model is called. LiteLLM is the transport;
this guard is the policy.

Run the gate that proves it:

```bash
cd backend && uv run pytest tests/test_pii_guard.py -v
```

## Tests

```bash
cd backend
uv sync --extra dev          # create the venv + install
uv run pytest -v             # guard, graph routing, ingestion (all offline)
```

## Evals (LangSmith — eval-only)

Prod PII traces go to **Langfuse**. **LangSmith** is wired *only* as the
prompt-regression harness, so the vow tone prompt can't silently regress into
Hallmark mush:

```bash
cd evals && uv run python run_evals.py
```

See [evals/README is inline in run_evals.py](evals/run_evals.py) and the
dataset at [evals/datasets/vow_tone.jsonl](evals/datasets/vow_tone.jsonl).

## Layout

```
litellm/     LiteLLM proxy config (routes + Langfuse callbacks)
backend/     FastAPI + LangGraph + ingestion + modules + observability
frontend/    Next.js 15 (dashboard, Story of Us reveal, private vow workspace)
evals/       LangSmith datasets + offline scoring
```

## Notes / production path

- **Langfuse**: this stack pins **v2** (Postgres-only) for a reliable
  one-command bring-up. For production, follow the Langfuse **v3** self-host
  guide (adds ClickHouse, Redis, S3/MinIO, and a worker) — the app only needs
  the public/secret keys and host, so the swap is config-only.
- **No secrets in code.** Everything is read from the environment;
  `.env` is git-ignored.

Detailed setup, the full PII data-flow model, and the eval rubric are documented
at the end of the build (Phase 8).
