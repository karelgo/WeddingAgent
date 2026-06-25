# Wedding Concierge

A self-hosted, **EU-data-resident** multi-agent wedding planning + keepsake
platform. Two faces:

1. **Operational** — a LangGraph supervisor routing to specialist agents
   (logistics, budget, guest) that answer over the couple's *own* documents.
2. **Sentimental** — two surprise modules:
   - **Story of Us** — an LLM-generated, **human-edited** relationship narrative
     + a guest quiz, revealed at the reception.
   - **Vow Assistant** — a private, retrieval-grounded tool that resurfaces
     forgotten shared moments and helps draft heartfelt, *non-AI-sounding* vows.

> **Compliance core.** All guest PII, relationship history, photos, and message
> exports stay on local infrastructure (a DGX Spark serving an OpenAI-compatible
> endpoint). They are *only* processed by the local model and **never** reach a
> cloud provider — enforced in code (see [The PII model](#the-pii-model)), not by
> convention.

---

## Architecture

```
                Next.js 15 frontend (dashboard · story reveal · private vows)
                                   │  HTTP
                                   ▼
                         FastAPI  (app/main.py)
        ┌──────────────┬──────────┴───────────┬───────────────────┐
        ▼              ▼                        ▼                   ▼
   /chat           /story                    /vows              /health
   LangGraph    Story of Us               Vow Assistant
   supervisor   (approval gate)           (private, HITL)
        │              │                        │
        └──────────────┴────────────┬──────────┘
                                     ▼
                         app/llm/gateway.py  ◀── the PII guard (fail closed)
                                     │
                                     ▼
                            LiteLLM proxy  ──► Langfuse (traces, cost)
              ┌──────────────────────┴───────────────────────┐
              ▼                                               ▼
   local-pii / local-embeddings                        cloud-creative
   (DGX Spark · ALL PII)                                (Anthropic→OpenAI,
                                                         NON-PII only)

   pgvector (Postgres)  ◀── ingestion: contracts, emails, guests, budget,
                            chat exports, captions, milestones (all PII-flagged)
```

---

## The PII model

This is the whole point, so it is enforced in code.

`backend/app/llm/tags.py` declares two tags and the only routes each may use:

```
PII      -> { local-pii, local-embeddings }     # local infrastructure ONLY
NON_PII  -> { local-pii, local-embeddings, cloud-creative }
```

`backend/app/llm/gateway.py` is the **single** way into any model:

- Every entry point (`complete`, `embed`) calls `enforce_route(tag, route)`
  **before** any model is touched. A PII-tagged request aimed at a cloud route
  raises `PIIRoutingError`, logs an error span to Langfuse, and **fails closed** —
  no model is called.
- "No bypass" is **structural**: `enforce_route` stamps a one-shot authorization
  into a `ContextVar` that the model-invocation seam consumes. Any code path that
  reaches a model without passing the guard raises `GuardBypassError`.

How tags flow through the app:

- **Ingestion** flags all relationship/guest/contract/budget content as PII.
- **Retrieval** (`ingest/embed.py:retrieve`) sets `pii_in_context = True` if any
  retrieved chunk is PII.
- **Agents** then call the gateway with `tag=PII` and the **local** route. The
  operational agents never use the cloud route at all.
- The **only** cloud-eligible path is the Vow Assistant's *generic* anti-cliché
  rules (`ANTI_AI_VOICE_RULES`) — text with no personal data. The user-facing
  rewrite of real content (`humanize()`) still runs local.

LiteLLM is the **transport**; this guard is the **policy** (see
[litellm/README.md](litellm/README.md)).

Prove it:

```bash
cd backend && uv run pytest tests/test_pii_guard.py -v   # 13 tests, fail-closed
```

---

## Quickstart

### Option A — full local stack (with a DGX Spark / vLLM endpoint)

```bash
cp .env.example .env
# Point DGX_SPARK_BASE_URL at your OpenAI-compatible server and set the model
# names (DGX_SPARK_MODEL=openai/<served-name>, DGX_SPARK_EMBED_MODEL=...).
docker compose up --build
```

### Option B — no-GPU demo (kick the tires, no model server)

Use the offline-safe backends. Retrieval uses a deterministic local embedder and
agents return grounded, templated answers — nothing leaves your machine, and no
GPU is needed.

```bash
cp .env.example .env
# in .env:
#   EMBEDDER_BACKEND=hashing
#   VECTOR_STORE_BACKEND=memory
docker compose up --build
```

| Service       | URL                   | Notes                              |
| ------------- | --------------------- | ---------------------------------- |
| Frontend      | http://localhost:3001 | dashboard · story · vows           |
| Backend (API) | http://localhost:8000 | FastAPI; `/docs` for OpenAPI       |
| Langfuse      | http://localhost:3000 | self-hosted prod tracing           |
| LiteLLM       | http://localhost:4000 | LLM gateway / routing / cost       |
| Postgres      | localhost:5432        | pgvector + the `langfuse` database |

With `VECTOR_STORE_BACKEND=pgvector`, seed the corpus once:

```bash
docker compose exec backend uv run python scripts/seed.py --query "when is the final venue payment due"
```

(In-memory mode auto-seeds the sample corpus on startup.)

---

## Open it on your iPhone (installable PWA)

The frontend is an installable Progressive Web App. The browser/phone only ever
talks to the **frontend** origin, which proxies `/api/*` to the backend
internally — so there's a single origin to expose, no CORS, and PII still only
flows between your own machines.

**Install (once):** open the app URL in Safari → **Share → Add to Home Screen**.
It gets the heart icon and launches fullscreen, like a native app.

**Reach it from anywhere — pick one:**

- **Tailscale (recommended — private, no domain, automatic HTTPS).** Install
  Tailscale on the host and your iPhone (same tailnet), then expose *only* the
  frontend over HTTPS:
  ```bash
  tailscale serve --bg 3001     # → https://<host>.<tailnet>.ts.net  (proxies :3001)
  ```
  Open that HTTPS URL on the iPhone and Add to Home Screen. Traffic stays inside
  your private tailnet; nothing is published to the internet.

- **Your own domain + automatic TLS (Caddy).** Point an A record at the host,
  open ports 80/443, then:
  ```bash
  DOMAIN=wedding.example.com docker compose --profile tls up -d
  ```
  Caddy fetches a Let's Encrypt cert and serves `https://wedding.example.com`.

- **Same WiFi only (no HTTPS).** `http://<computer-ip>:3001`
  (`ipconfig getifaddr en0` on macOS). Add-to-Home-Screen still works; but the
  offline service worker needs HTTPS, so prefer a tunnel.

> The service worker **never caches `/api`** responses, so PII is never persisted
> on the device. iOS needs HTTPS for the service worker — Tailscale/Caddy provide
> it automatically.

## Develop & test (local, no Docker)

```bash
cd backend
uv sync --extra dev
uv run pytest -v          # 46 tests, all offline (guard, ingest, graph, story, vows)
```

| Suite                 | Covers                                                   |
| --------------------- | -------------------------------------------------------- |
| `test_pii_guard.py`   | fail-closed routing, no-bypass (the hard gate)           |
| `test_ingest.py`      | loaders, chunking, PII flag propagation, retrieval       |
| `test_graph.py`       | intent routing; PII context forces the local route       |
| `test_story.py`       | reveal blocked until approved; quiz scoring              |
| `test_vows.py`        | grounded moments; personal content stays local; rubric   |

Smoke scripts:

```bash
uv run python scripts/seed.py                 # ingest sample corpus + retrieve
uv run python scripts/smoke_hello.py          # traced hello on the local route
```

---

## Evals (LangSmith — eval-only)

Prod PII traces go to **Langfuse**. **LangSmith** is wired *only* as the
prompt-regression harness, so the vow tone prompt can't silently regress into
Hallmark mush.

```bash
uv --directory backend run python ../evals/run_evals.py
```

- Runs **offline** by default: scores the
  [vow_tone dataset](evals/datasets/vow_tone.jsonl) with the rubric in
  `app/modules/vows.py:score_tone`, reports accuracy, and checks a generated
  draft beats a clichéd baseline.
- If `LANGSMITH_API_KEY` is set, it also pushes the dataset and logs an
  evaluation to LangSmith (EU endpoint). Tracing is enabled only for that run.

---

## Layout

```
litellm/     LiteLLM proxy config (routes + Langfuse callbacks) + README
backend/
  app/
    llm/        gateway.py (PII guard) + tags.py
    graph/      supervisor + agents/{logistics,budget,guest,surprise} + tools/
    ingest/     loaders, embed (chunk→pgvector), sample corpus
    modules/    story_of_us.py, vows.py
    observability/  langfuse_cb.py (prod) + langsmith.py (eval-only)
    api/        routes_chat / routes_story / routes_vows
    main.py
  tests/        the 5 suites above
  scripts/      seed.py, smoke_hello.py
frontend/     Next.js 15 (dashboard, Story of Us reveal, private vow workspace)
evals/        LangSmith datasets + offline scoring
```

---

## Production notes

- **Langfuse**: this stack pins **v2** (Postgres-only) for a reliable
  one-command bring-up. For production, follow the Langfuse **v3** self-host
  guide (adds ClickHouse, Redis, S3/MinIO, a worker); the app only needs the
  public/secret keys + host, so the swap is config-only.
- **LangChain/LangGraph** are pinned to the 0.3/0.2 line — the matrix the
  Langfuse v2 SDK callback handler supports.
- **No secrets in code.** Everything is read from the environment; `.env` is
  git-ignored. Replace every placeholder secret in `.env.example` before real use.
- **Data residency.** Set `LANGSMITH_ENDPOINT` to the EU host (default in
  `.env.example`) and keep the DGX endpoint on local infrastructure.
