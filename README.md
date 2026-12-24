<img src="assets/brand/banner-light.png" width="100%" alt="Cybersecurity Advisor for Small Business: know what to fix first. The drawing shows an inspection report shaped like a small shop. Three things in it are numbered in the order to fix them: an envelope in the letter slot, a laptop in the window and a key left in the door.">

# Cybersecurity Advisor for Small Business

[![CI status](https://github.com/uts58/smb-cybersecurity-advisor/actions/workflows/ci.yml/badge.svg)](https://github.com/uts58/smb-cybersecurity-advisor/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-17593F)](LICENSE)

An open-source AI cybersecurity advisor for small businesses. Ask a security question in plain English and get an answer based on NIST guidance, or work out what a risk could cost you. You run it yourself, with the AI vendor you choose.

**Status:** in development. The chat works today. A guided cybersecurity check-up for business owners is being built and isn't ready to use yet.

---

## Overview

### What works today

- **Security questions:** the advisor searches NIST SP 800-53 and the NIST Cybersecurity Framework (CSF) 2.0, then answers from what it finds.
- **Risk calculations:** expected yearly loss (ALE), return on security spending (ROSI), payback period and other common risk formulas.
- **Budget estimates:** a rough IT budget based on your revenue, and how much a safeguard cuts your expected yearly loss.

You can use it in a web chat or on the command line. The same tools run as an MCP server, so other MCP clients can use them too. To try it, go to [Setup](#setup).

### What we're building

The guided check-up will be a cybersecurity risk assessment for owners who aren't technical. You'll answer 15 plain questions and get your biggest risks ranked high, medium or low, a plan that says what to fix first, and a report you can share. It comes with a new website and sign-in. None of this is available yet. You can read the [roadmap](docs/roadmap.md) and the [design](docs/design/spec.md).

### Who it's for

- **Small business owners** are who the check-up is being designed for. Until it's ready, setting up the project takes some technical skill.
- **Developers and IT people** can run the chat today, connect the MCP server to their own tools, or build on the code.

### What it isn't

It gives general guidance, and AI answers can be wrong. It doesn't scan your computers, and it isn't an audit or proof that you comply with any law or standard. The project uses NIST's public documents but isn't affiliated with or endorsed by NIST.

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.11+ |
| **UI** | Streamlit |
| **LLM Orchestration** | LangChain + LangGraph (`create_react_agent`) |
| **Chat model** | Any OpenAI-compatible vendor with tool calling |
| **Tool Protocol** | MCP (streamable-HTTP server, port 8001) |
| **Embeddings** | Any OpenAI-compatible vendor (default model: Qwen3 Embedding 8B) |
| **NIST search** | PostgreSQL with pgvector |
| **Observability** | Langfuse (self-hosted) — traces, spans, token counts |
| **Trace Storage** | ClickHouse (columnar) + PostgreSQL (metadata) + Redis (queue) |
| **Blob Storage** | MinIO (S3-compatible, backs Langfuse event uploads) |
| **Package Manager** | uv |

---

## Project Structure

```
smb-cybersecurity-advisor/
├── agent/
│   └── agent.py              # MCPAgent — LangGraph ReAct agent over MCP HTTP
├── mcp_server/
│   ├── server.py             # MCP server
│   ├── database.py           # Connects with a login that can only read NIST text
│   └── tools/                # Calculator and search tools
├── nist_search/
│   ├── search.py             # Searches the NIST passages in the app database
│   ├── load.py               # One-time job that stores the passages there
│   ├── embedding.py          # Calls the embedding vendor
│   └── passages.py           # Reads the passage file, its version and citations
├── helper/
│   └── helper.py             # Output rendering and text sanitization
├── data/
│   ├── knowledge_base.jsonl  # NIST knowledge base, 1,186 passages (generated)
│   ├── nist_controls.json    # Every valid control ID and name (generated)
│   ├── nist_prose.jsonl      # Introductory passages from NIST's PDFs
│   ├── build_knowledge_base.py # Builds the two generated files from NIST's catalogs
│   ├── SOURCES.md            # Source versions, terms of use, how the text was prepared
│   ├── eval_dataset.jsonl    # Original 18 Q&A pairs, including calculator questions
│   ├── eval_dataset_v2.jsonl # 51 RAG Q&A pairs, used by the default eval
│   └── eval_runs/            # Per-question eval results
├── eval/
│   ├── configs/              # Eval configs (models, dataset, prompt version)
│   ├── run_ragas.py          # RAGAS scoring harness (faithfulness, recall, relevancy)
│   └── summarize.py          # Summary tables across eval runs
├── vendor.py                 # URL, key and model settings shared by chat and embeddings
├── main.py                   # Streamlit application entrypoint
├── cli.py                    # CLI entrypoint
├── mcp.json                  # MCP client config (Claude Desktop, etc.)
├── docker-compose.yml        # Full stack — PostgreSQL, API, MCP server, app
├── Dockerfile                # App container
└── pyproject.toml            # Dependencies (managed by uv)
```

---

## Prerequisites

- **Python** 3.11+
- **uv** — [install](https://docs.astral.sh/uv/getting-started/installation/)
- **Docker** — for running the full stack
- **A chat vendor** with an OpenAI-compatible API and a model that supports tool calling.
- **An embedding vendor** with an OpenAI-compatible API that serves Qwen3 Embedding 8B

### Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

```env
# Chat model — all three are required
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=

# Embedding model — the URL and key are required
EMBEDDING_BASE_URL=
EMBEDDING_API_KEY=
EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B

# Judge model — only needed to run the evals
JUDGE_LLM_BASE_URL=
JUDGE_LLM_API_KEY=
JUDGE_LLM_MODEL=

# Optional — defaults work for Docker Compose and local dev
MCP_SERVER_URL=http://localhost:8001/mcp

# Langfuse — pre-seeded on first startup, UI at http://localhost:3000
# LANGFUSE_HOST is read by the Python SDK; Docker Compose injects
# http://langfuse-server:3000 internally for the app container automatically
LANGFUSE_HOST=http://localhost:3000
LANGFUSE_PUBLIC_KEY=pk-lf-smb-cybersecurity-advisor-local
LANGFUSE_SECRET_KEY=sk-lf-smb-cybersecurity-advisor-local
LANGFUSE_USER_EMAIL=admin@smb-cybersecurity-advisor.local
LANGFUSE_USER_PASSWORD=changeme123

# MinIO — S3-compatible blob storage for Langfuse event uploads
# Console at http://localhost:9091
LANGFUSE_S3_ACCESS_KEY=minio
LANGFUSE_S3_SECRET_KEY=miniosecret
```

### Choosing vendors

Chat, embeddings and the eval judge are set separately, so they can come from different vendors. No vendor is built in. Each base URL is the part before `/chat/completions` or `/embeddings`. `EMBEDDING_MODEL` must match your vendor's own name for the model, because vendors name Qwen3 Embedding 8B differently.

The NIST library is loaded once for each embedding model and each version of the passages. Changing `EMBEDDING_MODEL`, or upgrading to a release with different passages, loads a new set and leaves the old one in place, about 20 MB each. A search only ever uses one complete set.

If your vendor rejects large requests, lower `EMBEDDING_BATCH_SIZE` (default 32 passages per request).

### Upgrading from an older version

- Set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` for your chat vendor. `GROQ_API_KEY` is no longer read, so remove it.
- Add `EMBEDDING_BASE_URL` and `EMBEDDING_API_KEY` to `.env`, plus `EMBEDDING_MODEL` if your vendor uses another name. `TEI_URL` and `TEI_MODEL` are no longer read.
- ChromaDB is gone. The NIST search now uses the app database, so the first start sends all passages to your embedding vendor again, about 300,000 tokens. Remove any `CHROMA_*` lines from `.env`; they are no longer read. You don't need to add anything.
- If you already have a `postgres_data` volume, create [the MCP server's login](#the-mcp-servers-login) once, before the full start.
- Your saved chats are copied to a new file the first time the app starts. The old file is left as it was.
- The old ChromaDB volume is no longer used, and nothing deletes it for you. Once the new search works, you can delete it yourself with `docker volume rm smb-cybersecurity-advisor_chroma_data`. The first part of the name is your project folder's name, so check it with `docker volume ls`.
- If you set `PROMPT_VERSION=v1`, remove it. `v2` is the default and tells the agent to cite control IDs and names.
- Set the five passwords described under [Setup](#docker-compose). If you had changed `APP_DB_PORT`, rename it to `POSTGRES_PORT`: `APP_DB_PORT` is now the port the API connects to.
- Start with `docker compose up -d --build --remove-orphans`, which also removes the old ChromaDB and embedding containers. Its `tei_cache` volume is no longer used. If you run Langfuse, pass both files, or this command removes its containers too: `docker compose -f docker-compose.yml -f docker-compose.langfuse.yml up -d --build --remove-orphans`.

---

## Setup

### Docker Compose

**First, set five passwords in `.env`:** `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `KEYCLOAK_DB_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD` and `KEYCLOAK_CLIENT_SECRET`. Docker Compose stops with an error for every command until all five are set. Use a different value for each, for example from `openssl rand -hex 32`.

The stack is split into two compose files — core app and observability — so you can run them independently.

**Core only** (PostgreSQL, API, MCP server, Streamlit):
```bash
docker compose up -d
```

**Full stack with Langfuse observability:**
```bash
docker compose -f docker-compose.yml -f docker-compose.langfuse.yml up -d
```

The first start runs a one-time job, `nist-load`, which sends all 1,186 passages to your embedding vendor. The MCP server and the app start only once every passage is stored. To take it one step at a time, follow [First run](#first-run-step-by-step).

| Service | URL | Credentials | Compose file |
|---------|-----|-------------|--------------|
| Streamlit UI | http://localhost:8501 | — | core |
| MCP server | http://localhost:8001/mcp | — | core |
| Langfuse UI | http://localhost:3000 | `admin@smb-cybersecurity-advisor.local` / `changeme123` | langfuse |
| MinIO Console | http://localhost:9091 | `minio` / `miniosecret` | langfuse |

The Langfuse project is pre-seeded with API keys matching the defaults in `.env.example`. If you override `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY`, update the values in `.env` to match.

To tear down only the observability stack (preserving core app data):
```bash
docker compose -f docker-compose.langfuse.yml down
```

### First run, step by step

These commands are for PowerShell on Windows, in the project folder, with Docker running and `.env` filled in. Your vendors bill you for what is sent.

If you started this project before the MCP server had its own login, [create that login](#the-mcp-servers-login) first.

**1. Load the NIST library.**

```powershell
docker compose up --build nist-load
```

This sends NIST's public text to your **embedding vendor**: 1,186 passages, about 300,000 tokens. It prints its progress and ends with `The NIST library is ready.` If it stops, run it again. It continues from the last saved batch, so at most one batch (32 passages) is paid for twice. Once everything is loaded, running it again sends nothing.

**2. Ask a first question.**

```powershell
docker compose up -d --build
docker compose exec app python cli.py
```

Type a question, then `exit` to leave. You can also use the web chat at http://localhost:8501. For each question:

- your **chat vendor** gets the conversation so far, our instructions and the NIST passages that were found
- your **embedding vendor** gets the search text the chat model writes from your question

With Langfuse set up, the conversation is also recorded there.

**3. Try the eval on three questions.** It runs outside Docker, so it needs [uv](https://docs.astral.sh/uv/getting-started/installation/) and the `JUDGE_LLM_*` settings.

```powershell
uv sync --group eval
$env:APP_DB_HOST = "localhost"; $env:APP_DB_PORT = "5442"
uv run python -m eval.run_ragas --config eval/configs/default.yaml --limit 3
```

It stops after three questions. For each one:

- your **embedding vendor** gets 3 short requests: the question twice, and one question the judge writes
- your **chat vendor** gets 1 request: the question and five NIST passages
- your **judge vendor** gets about 4 requests: the question, the answer, the passages and the expected answer

Check the scores and what your vendors charged. To stop here, do nothing more.

**4. Run the full baseline.** The same command without `--limit` scores the other 48 questions and keeps the first three. You can stop it with Ctrl+C and run it again to continue.

```powershell
uv run python -m eval.run_ragas --config eval/configs/default.yaml
```

The two `$env:` values last until you close the window, and point programs outside Docker at the PostgreSQL container. If you changed `POSTGRES_PORT`, use that port. If you use your own database, skip that line. On macOS and Linux, use `export APP_DB_HOST=localhost APP_DB_PORT=5442` instead.

### Local (without Docker)

Langfuse tracing is optional when running locally — the agent skips it if `LANGFUSE_PUBLIC_KEY` or `LANGFUSE_SECRET_KEY` are absent from `.env`. To trace locally, run the full Docker Compose stack and point `LANGFUSE_HOST` at `http://localhost:3000`.

**1. Load the NIST library** into the PostgreSQL container, then point your shell at it with `APP_DB_HOST` and `APP_DB_PORT` as in [First run](#first-run-step-by-step):
```bash
docker compose up --build nist-load
```

**2. Install dependencies:**
```bash
uv sync
```

**3. Start the MCP server:**
```bash
uv run python -m mcp_server
```

**4. Run the app** (in a separate terminal, once the server is listening):
```bash
uv run streamlit run main.py
```

Or the CLI:
```bash
uv run python cli.py
```

---

## Database and API

The new product's API is in `api/`. So far it has only a health check. Its data lives in one PostgreSQL server with two databases, `app` and `keycloak`. Each has its own login role, which is refused by the other database. The `app` database also holds the NIST search, using pgvector.

The connection details for both databases are in `.env`. The values in `.env.example` match the PostgreSQL container, so they work as they are once the passwords from [Setup](#docker-compose) are filled in.

`docker compose up -d` starts PostgreSQL, applies the migrations once, and starts the API. To start only this part, run `docker compose up -d --build api`.

| Service | Address | Change the port with |
|---------|---------|----------------------|
| API health check | http://localhost:8002/health | `API_PORT` |
| PostgreSQL | `localhost:5442` | `POSTGRES_PORT` |

**Using your own database.** Change that database's lines in `.env`: `APP_DB_*` for the app, `KEYCLOAK_DB_*` for Keycloak. The database and user must already exist, and the user must be allowed to create tables. The app database also needs the pgvector extension: run `CREATE EXTENSION vector;` in it, which often takes an administrator. Set the SSL mode to `require` if your server expects encrypted connections. The PostgreSQL container still starts, still needs its passwords, and sits unused.

**Changing passwords or setup on an existing volume.** `db/init/10-databases.sql` runs by itself only when the `postgres_data` volume is empty. After changing a service password in `.env`, or updating that file, run it again by hand. It keeps your data. A new database or user name creates a new, empty database or a new user. Nothing is renamed or moved.

```bash
docker compose up -d postgres
docker compose exec -u postgres postgres sh -c "psql -f /docker-entrypoint-initdb.d/10-databases.sql"
docker compose up -d api
```

This does not change the administrator password. For that, run `docker compose exec -u postgres postgres psql -c '\password'`, then update `.env`.

**Working on the API.** To run it outside Docker with the PostgreSQL container, set `APP_DB_HOST=localhost` and `APP_DB_PORT=5442` in your shell. They override `.env`.

```bash
uv run alembic -c api/alembic.ini upgrade head                              # apply migrations
uv run alembic -c api/alembic.ini revision --autogenerate -m "add a table"  # write a new one
uv run python -m api                                                        # run without Docker
```

The tests in `tests/test_api.py` need PostgreSQL running, with `APP_DB_PASSWORD` and `KEYCLOAK_DB_PASSWORD` set in your shell, plus any names, users or `POSTGRES_PORT` you changed. Tests that need the database are skipped without them. They don't change your app tables.

---

## Sign-in (Keycloak)

[Keycloak](https://www.keycloak.org/) will handle accounts, passwords and sign-in for the new website. The website doesn't use it yet. `docker compose up -d` starts it, or start only this part with `docker compose up -d keycloak`. The first start sets up a realm, Keycloak's name for a set of accounts and rules, from `keycloak/import/cybersecurity-advisor-realm.json`.

| Service | Address | Change the port with |
|---------|---------|----------------------|
| Keycloak | http://localhost:8180 | `KEYCLOAK_PORT` |
| Emails Keycloak sends ([Mailpit](https://mailpit.axllent.org/)) | http://localhost:8025 | `MAILPIT_PORT` |

By default, verification and reset emails go to Mailpit only, and none leave your machine.

**Running the app at a real address, or sending real emails.** Keycloak is part of the app, so it needs to know both. Set its public address (`KEYCLOAK_URL`), the website's address (`WEBSITE_URL`) and your mail server (`KEYCLOAK_SMTP_*`) in `.env` before the first start. After that, only `KEYCLOAK_URL` is read again; change the others in the realm, as described below. Going online also needs HTTPS and proxy settings, which this setup doesn't cover yet.

**For the website and the API,** with the default addresses:

| Setting | Value |
|---------|-------|
| Issuer | `http://localhost:8180/realms/cybersecurity-advisor`, also in tokens requested from inside Compose |
| Address for other containers | `http://keycloak:8080/realms/cybersecurity-advisor` |
| Website client | `cybersecurity-advisor-web`, with the secret in `KEYCLOAK_CLIENT_SECRET` |
| Audience the API must check | `cybersecurity-advisor-api` |
| Allowed return address | `http://localhost:3100/api/auth/callback/keycloak` |
| Allowed address after sign-out | `http://localhost:3100/` |

**Changing the realm later.** Keycloak [skips the import](https://www.keycloak.org/server/importExport) when the realm already exists, so editing the file changes new installations only. Make the same change by hand on an existing one. The admin website is turned off, so open a shell in the container with `docker compose exec keycloak bash` and use [its admin tool](https://www.keycloak.org/docs/latest/server_admin/#admin-cli):

```bash
cd /opt/keycloak/bin
./kcadm.sh config credentials --config /tmp/kcadm.config --server http://localhost:8080 --realm master --user admin --password "$KCRAW_BOOTSTRAP_ADMIN_PASSWORD"

# Change a realm setting
./kcadm.sh update realms/cybersecurity-advisor --config /tmp/kcadm.config -s ssoSessionIdleTimeout=3600

# Use a new KEYCLOAK_CLIENT_SECRET, after changing it in .env and running "docker compose up -d keycloak"
id=$(./kcadm.sh get clients --config /tmp/kcadm.config -r cybersecurity-advisor -q clientId=cybersecurity-advisor-web --fields id --format csv --noquotes)
./kcadm.sh update "clients/$id" --config /tmp/kcadm.config -r cybersecurity-advisor -s "secret=$KEYCLOAK_CLIENT_SECRET"
```

`KEYCLOAK_ADMIN_PASSWORD` is also used on the first start only. Change it later with `./kcadm.sh set-password --config /tmp/kcadm.config -r master --username admin --new-password ...`, then update `.env`.

**This setup is for your own machine.** It uses plain HTTP, because there is no certificate for `localhost`. Before putting Keycloak online, use HTTPS and a proxy that exposes only the [paths Keycloak recommends](https://www.keycloak.org/server/reverseproxy), which leaves out `/admin/` and `/realms/master/`.

The tests in `tests/test_keycloak.py` need Keycloak running and `KEYCLOAK_CLIENT_SECRET` set in your shell. They leave test accounts behind, so run them against a throwaway copy.

---

## MCP Server

The tools run as a standalone HTTP server (streamable-HTTP transport, port 8001). Any MCP-compatible client can connect to it directly.

**Run locally:**
```bash
uv run python -m mcp_server
# → listening on http://localhost:8001/mcp
```

**Connect Claude Desktop** — add to your `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "smb-cybersecurity-advisor": {
      "url": "http://localhost:8001/mcp",
      "transport": "streamable-http"
    }
  }
}
```

> The NIST library must be loaded before the MCP server starts.

### The MCP server's login

The MCP server has no sign-in, so it connects to the app database with a login of its own, `mcp_reader`, that has no rights to any table. It can read the NIST passages only because that one table is open to every login, and PostgreSQL keeps every other table closed to it, including ones added later.

The PostgreSQL container creates this login on a new volume, and the defaults for `MCP_DB_USER` and `MCP_DB_PASSWORD` work as they are. The password can have a known default because the login reaches only public NIST text. The server also refuses to start with a login that can read any other table.

**If your `postgres_data` volume already exists,** create the login once. It is safe to repeat:

```bash
docker compose up -d --wait postgres
docker compose exec -u postgres postgres psql -f /docker-entrypoint-initdb.d/20-mcp-reader.sql
```

**If you use your own PostgreSQL,** create it there as an administrator, with a password of your own, and put both values in `.env`. Replace `app` with your database's name:

```sql
CREATE ROLE mcp_reader LOGIN PASSWORD 'choose-one';
GRANT CONNECT ON DATABASE app TO mcp_reader;
```

---

## Knowledge Base

The advisor searches 1,186 passages of NIST text:

| Framework | Passages |
|---|---|
| NIST CSF 2.0 | 6 Functions, 22 Categories, 106 Subcategories, 10 introductory sections |
| NIST SP 800-53 Rev 5 (release 5.2.0) | 20 families, 300 controls, 714 control enhancements, 2 introductory sections |
| NIST SP 1299, the CSF 2.0 overview guide | 6 sections |

Each passage carries its framework, control ID and name, or a section label if it is introductory text. Search results include these in a `cite_as` field, and the agent is told to cite only passages it retrieved.

Code that refers to controls should check them against `data/nist_controls.json`, which lists every valid ID and name, and withdrawn ones separately. Sources and terms of use are in [data/SOURCES.md](data/SOURCES.md).

---

## Available Tools

| Tool | Description |
|------|-------------|
| `retrieve_cyber_context` | Semantic search over the NIST knowledge base, with the control ID and name of each result |
| `calc_it_budget` | Estimate IT budget (~1.47% of revenue) |
| `calc_sle` | Single Loss Expectancy (Asset Value × Exposure Factor) |
| `calc_aro` | Annual Rate of Occurrence |
| `calc_ale` | Annualized Loss Expectancy (SLE × ARO) |
| `calc_rosi` | Return on Security Investment |
| `calc_risk` | Basic risk score (Threat × Vulnerability × Impact) |
| `calc_risk_reduction` | Risk reduction percentage after controls |
| `calc_safeguard_value` | Value of a security control (ALE before − after) |
| `calc_payback_period` | Investment payback in years |
| `calc_it_risk_score` | Normalized IT risk score (0–100) |

---

## Observability

Every agent run is traced end-to-end in Langfuse — LLM calls, tool invocations, token counts, and latency. Open the Langfuse UI at `http://localhost:3000` and navigate to **Traces** to inspect runs.

Tracing is gated on `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` being set in `.env`. If either is missing, the agent runs without tracing — no errors.

---

## Evaluation

The default eval uses 51 knowledge and application questions in `data/eval_dataset_v2.jsonl`, covering NIST CSF 2.0 and NIST SP 800-53. The original set of 18 questions, which includes 7 calculator questions, is in `data/eval_dataset.jsonl`.

The RAGAS harness at `eval/run_ragas.py` scores the knowledge/application questions on three metrics:

| Metric | What it measures |
|--------|------------------|
| `faithfulness` | Is the answer grounded in the retrieved contexts? |
| `context_recall` | Did retrieval surface the facts present in the ground-truth answer? |
| `answer_relevancy` | Does the answer actually address the question? |

Calculator questions are skipped — they're tool-use, not RAG.

**Run it:**
```bash
# Load the NIST library first, and set APP_DB_HOST and APP_DB_PORT (see "First run")
uv sync --group eval
uv run python -m eval.run_ragas --config eval/configs/default.yaml
uv run python eval/summarize.py                  # summary table for every saved run
```

Add `--limit 3` for a small trial. [First run](#first-run-step-by-step) says what is sent to each vendor.

Per-question scores print to stdout and persist to the config's `results_path`. Questions already in that file are skipped, so an interrupted run can be resumed; use a new path to start over.

The eval uses the app's own `LLM_*` and `EMBEDDING_*` settings, plus `JUDGE_LLM_BASE_URL`, `JUDGE_LLM_API_KEY` and `JUDGE_LLM_MODEL` for the judge. The run stops if the judge and the answer model are the same, because the model would be marking its own work. If your judge needs vendor-specific request options, add them under `judge` in the config; `eval/configs/default.yaml` shows how.

Each saved row records the models used, and a run refuses to continue a file made with other models.

### Latest results

There is no current baseline. The knowledge base now contains NIST documents only, with one passage per control, which changes what retrieval returns, so scores from before that change do not describe the current system. A NIST-only baseline is pending.

`data/eval_runs/pre_nist_only_partial.json` holds 36 of the 75 rows from the previous run, kept for reference. It is not a baseline: the other rows were removed, so its averages should not be compared with a new run. `data/eval_results_v1.json` holds 11 rows of an older run for the same reason.

Record the baseline by running the eval above, checking that all 51 questions were scored, and copying `data/eval_runs/default.json` to `data/eval_runs/baseline.json`.

### Prompt versioning

Both the agent's system prompt and the eval-time RAG prompt live in `prompts.py` as a versioned registry. The agent picks its active version from `Settings.prompt_version` (env: `PROMPT_VERSION`); the eval harness reads `prompt_version` from its config. Every Langfuse trace is tagged with `prompt_version` as metadata, so you can filter runs by version in the Langfuse UI to compare quality across prompt revisions.

The current version is `v2`, which adds rules for citing sources.

To A/B a new prompt: add a `v3` entry to `AGENT_SYSTEM` and/or `EVAL_RAG` in `prompts.py`, copy `eval/configs/default.yaml` to `eval/configs/prompt_v3.yaml`, set `prompt_version: v3` and a new `results_path` in the copy, then:

```bash
uv run python -m eval.run_ragas --config eval/configs/prompt_v3.yaml
uv run python eval/summarize.py
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `The app database reported: ...` | Outside Docker, set `APP_DB_HOST` and `APP_DB_PORT` as in [First run](#first-run-step-by-step). For a refused `mcp_reader` login, see [The MCP server's login](#the-mcp-servers-login) |
| `LLM_API_KEY is not set` (or another setting) | Add the named setting to `.env` or export it in your shell |
| MCP server fails to start | Run `docker compose logs mcp-server`; it names the problem |
| `service "nist-load" didn't complete successfully` | Run `docker compose logs nist-load`, fix the error shown, then start again to continue |
| `The vendor's vectors ... changed length` | The vendor now serves another model or size under the same name. Use another vendor's name for the model, or remove that model's rows from `nist_passages` in the app database, then load again |
| Slow first run | The NIST library is being loaded; later starts skip this. Follow it with `docker compose logs -f nist-load` |
| Agent can't reach MCP server | Check `docker compose logs nist-load mcp-server`, then `MCP_SERVER_URL` in `.env` — default is `http://localhost:8001/mcp` |
| Langfuse login fails | Wipe both Postgres and ClickHouse volumes and restart: `docker compose down && docker volume rm smb-cybersecurity-advisor_langfuse_db smb-cybersecurity-advisor_langfuse_clickhouse && docker compose up -d` |
| No traces in Langfuse | Verify `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` in `.env` match **Settings → API Keys** in the Langfuse UI |

---

## Security Notes

- Never commit API keys — keep `.env` in `.gitignore`
- Rotate your vendor API keys regularly
- Questions, and the knowledge base passages, are sent to the vendors you configure
- The MCP server listens on port 8001 — restrict access if deploying beyond localhost
- Default Langfuse secrets (`NEXTAUTH_SECRET`, `SALT`, `ENCRYPTION_KEY`) in `.env.example` are placeholders — generate real values before exposing Langfuse beyond localhost