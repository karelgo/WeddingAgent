# Vow Atelier

**An agentic studio for writing wedding vows that sound like _you_.**

Most vows sound the same because people sit down to a blank page and reach for
clichés — _my best friend, my soulmate, happily ever after_. Vow Atelier does the
opposite. It helps you **remember the real moments**, **say them in your own
voice**, and **deliver them without falling apart** — grounded entirely in your
own memories, on a model that runs on **your own infrastructure**.

> **Privacy is the whole point, and it is enforced in code.** Your memories,
> drafts, and finished vows are processed *only* by a local model and **never**
> reach a cloud provider — enforced by a fail-closed PII guard
> (see [The privacy model](#the-privacy-model)), not by convention. The one
> exception is the generic inspiration library, which contains no personal data.

---

## What it does

Six surfaces, one agentic backend:

| Surface        | What it's for                                                                             |
| -------------- | ----------------------------------------------------------------------------------------- |
| **Copilot**    | A chat that classifies what you need and routes you to the right tool, doing light work inline. |
| **Interview**  | A guided, adaptive Q&A that draws out concrete stories and distils them into *moments*.   |
| **Write**      | Draft from your chosen moments; live cliché highlighting, reading-time, promise counting; de-cliché ("sound like me"); critique; translate; export. |
| **Inspire**    | A library of vow **traditions** (secular, humanist, Christian, Jewish, Hindu, Quaker, handfasting, …), structural **templates**, and public-domain **quotes**. |
| **Deliver**    | Reading-time estimate, breath marks, emotional beats, practice notes, and a phone **teleprompter**. |
| **Balance**    | Compare two partners' drafts by the numbers — length, promises, accidentally-identical lines — **without either partner reading the other's words**. |

Everything degrades gracefully: with no model server running, the app still
surfaces real moments, scores tone, detects clichés, times delivery, and checks
balance — all deterministic and offline.

---

## The agentic architecture

The Copilot is a **LangGraph supervisor** that classifies intent (deterministic
keyword scoring, with the local model only as a tie-breaker) and routes to a
specialist node. Each node delegates to a focused module:

```
        Next.js 15 PWA  (copilot · interview · write · inspire · deliver · balance)
                                   │  HTTP  (/api/* proxied → backend)
                                   ▼
                         FastAPI  (app/main.py)
                                   │
                   ┌───────────────┴───────────────┐
                   ▼                                ▼
        /copilot  → LangGraph supervisor      the vow modules
        classify intent → specialist node     ├ vows       (draft · outline · humanize · translate)
         remember · draft · refine ·          ├ interview  (adaptive questions → moments)
         critique · structure · deliver ·     ├ analysis   (cliché spans · tone · reading time · promises)
         inspire · balance · interview        ├ critique   (scored feedback, never a rewrite)
                   │                           ├ balance    (two-draft harmony, deterministic)
                   ▼                           ├ delivery   (breath marks · beats · teleprompter)
        app/graph/tools/rag.py  ──►  retrieval └ library    (traditions · templates · quotes)
                   │
                   ▼
        app/llm/gateway.py  ◀── the PII guard (fail closed)
                   │
                   ▼
          LiteLLM proxy  ──► Langfuse (traces, cost)
       ┌───────────┴───────────────┐
       ▼                           ▼
  local-pii / local-embeddings   cloud-creative
  (your model server · ALL       (Anthropic→OpenAI,
   personal content)              generic phrasing only)

  pgvector (Postgres)  ◀── your memories: milestones, notes, captions,
                           chat exports, love letters, interview answers
```

---

## The privacy model

This is enforced in code, not by convention.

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

- **Ingestion** flags every memory (milestones, notes, captions, chats, letters,
  interview answers) as PII.
- **Retrieval** sets `pii_in_context = True` if any retrieved chunk is PII.
- **Every vow module** — drafting, humanizing, the interview's adaptive
  follow-ups, translation, critique coaching — calls the gateway with `tag=PII`
  and the **local** route. Analysis, delivery, and balance are pure functions and
  call no model at all.
- The **only** cloud-eligible path is the inspiration library's *generic* phrasing
  (`vows.refine_style_guide`, `ANTI_AI_VOICE_RULES`) — text with no personal data.

Prove it:

```bash
cd backend && uv run pytest tests/test_pii_guard.py -v   # the fail-closed hard gate
```

---

## Quickstart

### Option A — full local stack (with your own model server)

```bash
cp .env.example .env
# Point DGX_SPARK_BASE_URL at your OpenAI-compatible server (vLLM/Ollama/…) and
# set the model names (DGX_SPARK_MODEL=openai/<served-name>, DGX_SPARK_EMBED_MODEL=…).
docker compose up --build
```

### Option B — no-GPU demo (kick the tires, no model server)

Use the offline-safe backends. Retrieval uses a deterministic local embedder,
drafting returns grounded templated variants, and all the deterministic tools
(cliché detection, tone, reading time, balance, delivery) work fully — nothing
leaves your machine and no GPU is needed.

```bash
cp .env.example .env
# in .env:
#   EMBEDDER_BACKEND=hashing
#   VECTOR_STORE_BACKEND=memory
docker compose up --build
```

| Service       | URL                   | Notes                                |
| ------------- | --------------------- | ------------------------------------ |
| Frontend      | http://localhost:3001 | copilot · interview · write · …      |
| Backend (API) | http://localhost:8000 | FastAPI; `/docs` for OpenAPI         |
| Langfuse      | http://localhost:3000 | self-hosted prod tracing             |
| LiteLLM       | http://localhost:4000 | LLM gateway / routing / cost         |
| Postgres      | localhost:5432        | pgvector + the `langfuse` database   |

With `VECTOR_STORE_BACKEND=pgvector`, seed the sample memories once:

```bash
docker compose exec backend uv run python scripts/seed.py --query "the proposal at the lighthouse"
```

(In-memory mode auto-seeds the sample memories on startup.)

---

## Open it on your iPhone (installable PWA)

The frontend is an installable Progressive Web App. The browser/phone only ever
talks to the **frontend** origin, which proxies `/api/*` to the backend
internally — so there's a single origin to expose, no CORS, and personal content
still only flows between your own machines.

**Install (once):** open the app URL in Safari → **Share → Add to Home Screen**.

**Reach it from anywhere — pick one:**

- **Tailscale (recommended — private, no domain, automatic HTTPS).**
  ```bash
  tailscale serve --bg 3001     # → https://<host>.<tailnet>.ts.net  (proxies :3001)
  ```
- **Your own domain + automatic TLS (Caddy).**
  ```bash
  DOMAIN=vows.example.com docker compose --profile tls up -d
  ```
- **Same WiFi only (no HTTPS).** `http://<computer-ip>:3001`

> The service worker **never caches `/api`** responses, so drafts and memories are
> never persisted on the device. iOS needs HTTPS for the service worker —
> Tailscale/Caddy provide it automatically.

## Develop & test (local, no Docker)

```bash
cd backend
uv sync --extra dev
uv run pytest -v          # offline: guard, ingest, analysis, vows, interview, critique, balance, delivery, library, copilot
```

| Suite               | Covers                                                      |
| ------------------- | ---------------------------------------------------------- |
| `test_pii_guard.py` | fail-closed routing, no-bypass (the hard gate)             |
| `test_ingest.py`    | memory loaders, chunking, PII-flag propagation, retrieval  |
| `test_analysis.py`  | cliché spans, tone rubric, reading time, promise detection |
| `test_vows.py`      | grounded moments; personal content stays local; drafting   |
| `test_interview.py` | adaptive question selection; synthesis stays local         |
| `test_critique.py`  | deterministic scoring; coaching stays local                |
| `test_balance.py`   | metric comparison; no model call; shared-line detection    |
| `test_delivery.py`  | breath marks, beats, teleprompter                          |
| `test_library.py`   | traditions / templates / quotes / prompts                  |
| `test_copilot.py`   | intent routing; PII forces the local route                 |

Smoke scripts:

```bash
uv run python scripts/seed.py                 # ingest sample memories + retrieve
uv run python scripts/smoke_hello.py          # traced hello on the local route
```

---

## Evals (LangSmith — eval-only)

Prod traces go to **Langfuse**. **LangSmith** is wired *only* as the
prompt-regression harness, so the vow tone prompt can't silently regress into
Hallmark mush.

```bash
uv --directory backend run python ../evals/run_evals.py
```

- Runs **offline** by default: scores the
  [vow_tone dataset](evals/datasets/vow_tone.jsonl) with the rubric in
  `app/modules/analysis.py:score_tone`, reports accuracy, and checks a generated
  draft beats a clichéd baseline.
- If `LANGSMITH_API_KEY` is set, it also pushes the dataset and logs an
  evaluation to LangSmith (EU endpoint).

---

## Layout

```
litellm/     LiteLLM proxy config (routes + Langfuse callbacks) + README
backend/
  app/
    llm/        gateway.py (PII guard) + tags.py
    graph/      supervisor (intent routing) + agents/nodes.py + tools/rag.py
    ingest/     loaders (memories), embed (chunk→pgvector), sample corpus
    modules/    vows · interview · analysis · critique · balance · delivery · library
    observability/  langfuse_cb.py (prod) + langsmith.py (eval-only)
    api/        routes_{copilot,vows,interview,critique,balance,delivery,library,memories}
    main.py
  tests/        the 10 suites above
  scripts/      seed.py, smoke_hello.py
  sample_data/  milestones · memory notes · captions · chat export · love letter
frontend/     Next.js 15 PWA (home/copilot · interview · write · inspire · deliver · balance)
evals/        LangSmith dataset + offline scoring
```

---

## Production notes

- **Langfuse**: this stack pins **v2** (Postgres-only) for a reliable
  one-command bring-up. For production, follow the Langfuse **v3** self-host
  guide; the app only needs the public/secret keys + host, so the swap is
  config-only.
- **LangChain/LangGraph** are pinned to the 0.3/0.2 line — the matrix the
  Langfuse v2 SDK callback handler supports.
- **No secrets in code.** Everything is read from the environment; `.env` is
  git-ignored. Replace every placeholder secret in `.env.example` before real use.
- **Data residency.** Set `LANGSMITH_ENDPOINT` to the EU host (default in
  `.env.example`) and keep the model endpoint on local infrastructure.
