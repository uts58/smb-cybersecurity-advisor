# 0001: Product architecture

Status: **Accepted** by the founder on 2026-12-24. Written 2026-12-24. Build progress is in the [roadmap](../roadmap.md).

**Founder decisions, 2026-12-24:**

- One PostgreSQL server with two databases: one for Keycloak, one for the app.
- No dollar figures in the check-up, results, action plan or report.
- pgvector replaces ChromaDB. The NIST search lives in the app database.

## Summary

A business owner signs in, answers plain questions, and sees their top risks. An action plan, report and chat follow. The proposal:

- Add two programs to this repo: a Next.js website and a Python API. The existing agent, calculators and NIST search run inside the API.
- Keycloak handles passwords and sign-in. One PostgreSQL server holds two databases, for Keycloak and the app. The app database also holds the NIST search, using pgvector. Everything runs locally with Docker Compose.
- **Risks are ranked high, medium or low by fixed, tested rules, with the reason shown. Code and reviewed data decide rankings and control IDs. The AI only explains them.**
- Users can bring their own AI vendor. Their keys are encrypted, and we never show them again.

**The main risk is the scoring rules.** They are expert judgment, so we must label and review them.

```mermaid
flowchart LR
  B[Browser] --> W[Next.js website]
  B -->|sign in| K[Keycloak]
  W --> A[Python API: check-ups, risk ranking, agent]
  subgraph P[One PostgreSQL server]
    KD[(Keycloak database)]
    AD[(App database, with NIST search)]
  end
  K --> KD
  W --> AD
  A --> AD
  A --> V[AI vendor]
  M[MCP server, optional] --> AD
  X[Outside AI clients] --> M
```

## Decisions

### 1. Layout and services

**Add `web/` (Next.js) and `api/` (Python) at the top level. Leave existing Python folders in place.** Reviewed questions and scoring rules go in `content/`.

**The app's agent calls its tools directly as Python functions. The MCP server becomes optional, for outside clients.** A one-time Compose job loads the NIST passages into the app database for both.

*Alternative:* keep calling tools over MCP. That adds a service that can fail and has no sign-in, so it must never receive customer data.

### 2. API

**Use FastAPI.** It fits the existing Python and has [built-in streaming](https://fastapi.tiangolo.com/tutorial/server-sent-events/) (server-sent events, including over POST). The browser calls only the website, which forwards requests and streams to the API.

**Generate TypeScript types from the API's description with [openapi-typescript](https://openapi-ts.dev/introduction).** CI fails if they are out of date.

*Alternatives:* an API in Next.js would split the logic across two languages. Hey API, which FastAPI's docs suggest, is still [in initial development](https://heyapi.dev/openapi-ts/get-started). Our choice is in maintenance mode, but is cheap to replace.

### 3. Sign-in

**Use Keycloak's authorization code flow with PKCE, run by the Next.js server through [Better Auth](https://www.better-auth.com/docs/plugins/generic-oauth).**

- **Sessions and tokens:** Better Auth keeps these in the app database, in their own schema, never in Keycloak's database. Token encryption is on, using [`encryptOAuthTokens`](https://www.better-auth.com/docs/reference/options) (off by default). The browser gets only an HttpOnly, SameSite session cookie. Requests that change data also check their origin.
- **API checks:** signature (RS256 only), issuer, expiry and audience, using Keycloak's public keys. Keycloak needs an [audience mapper](https://www.keycloak.org/docs/latest/server_admin/#_audience_hardcoded) for this.
- **Realm:** a JSON file in the repo, with the client secret as an environment placeholder. Keycloak [skips the import if the realm exists](https://www.keycloak.org/server/importExport), so later changes need an update by hand, described in the README. The realm, client and audience names are there too.
- **Local use:** Keycloak has a fixed public address plus [internal access for containers](https://www.keycloak.org/server/hostname). A mail catcher receives verification emails. The website uses port 3100; Langfuse has 3000.

*Alternative:* Auth.js. It is [now part of Better Auth](https://better-auth.com/blog/authjs-joins-better-auth), and version 5 never left beta.

### 4. Data

**Run one PostgreSQL server, in one container, with a Keycloak database and an app database.**

- **Access:** each database has its own login role and password. PostgreSQL [lets every role connect to every database by default](https://www.postgresql.org/docs/current/ddl-priv.html), so we revoke `CONNECT` from `PUBLIC` and grant it only to the matching role. Neither service uses the superuser.
- **Connection details:** host, port, name, user, password and SSL mode for each database come from the env file. The defaults match the Compose container; anyone can point them at their own server.
- **Setup:** on a fresh volume, an init script creates both roles and databases, with names and passwords from the env file. Init scripts [don't run on an existing volume](https://hub.docker.com/_/postgres), so later changes need a documented manual step.
- **Trade-off:** one restart or upgrade affects both.

**Keep the NIST search in the app database, using [pgvector](https://github.com/pgvector/pgvector).** This replaces ChromaDB, so there is one less service to run and back up.

- **Size limit:** our embedding model, Qwen3 Embedding 8B, gives 4,096 numbers per passage. pgvector [stores up to 16,000](https://github.com/pgvector/pgvector#vector-type), but its [HNSW](https://github.com/pgvector/pgvector#hnsw) and [IVFFlat](https://github.com/pgvector/pgvector#ivfflat) indexes stop at 2,000 for the `vector` type and 4,000 for `halfvec`.
- **No vector index:** without one, pgvector [searches every passage and gives exact results](https://github.com/pgvector/pgvector#indexing). That is its default, and is fine for our few thousand passages. Revisit this if the collection grows a lot.
- **Setup:** only a superuser may create the extension, so the init script does it, not a migration.
- **MCP server's access:** it uses its own login, which has no rights to any table. The passages table alone is open to every login, and PostgreSQL keeps new tables private, so customer tables stay closed without further setup.

*Alternative:* keep ChromaDB. It works, but is a second database to run.

The app's main tables:

| Table | Holds |
|---|---|
| users | Keycloak ID, email |
| businesses | name; size or industry only if the scoring uses them |
| memberships | user, business, role |
| checkups, answers | question-set version and answers |
| results | risk levels, reasons, control IDs, rules version |
| NIST passages | text, control IDs, embedding |
| plans, plan_items | step 5 |
| chats, messages | step 5 |
| user_ai_settings, ai_usage | step 5 settings; daily counts |

**Use SQLAlchemy with Alembic migrations.** *Alternative:* a TypeScript tool such as Prisma, but the API owns this data.

**Ownership:** each business record carries a business ID, and all access goes through one shared check that the signed-in user is a member. Others get "not found". A CI test tries every route as a second user. *Alternative:* PostgreSQL row-level security. It means more setup; revisit it with IT provider accounts.

**IT providers later:** `memberships` already allows one user to have several businesses. For now, one each.

**Deletion:** deleting an account removes all its rows, including sessions and keys, then sends the user to Keycloak's own [delete-account step](https://www.keycloak.org/docs/latest/server_admin/#enabling-the-delete-account-capability), which is enabled. A sign-in request with `kc_action=delete_account` opens it, after asking for the password again. Langfuse currently records full chats, so tracing must be off, or exclude content, for real users.

### 5. Risk results

**Fixed rules over the answers rank each risk high, medium or low and show the reason**, such as "High, because email has no second sign-in step."

| Code and reviewed data | AI |
|---|---|
| Questions, scoring rules, ranking, reasons | Plain-language explanation |
| NIST control IDs | Answers to follow-up questions |
| Plan actions, their order and effort | Report wording |

The AI receives finished results. We show standard wording instead of its text if it contains a control ID or risk level that contradicts them, or any dollar figure.

**The rules are expert judgment, and the product will say so.** Security drafts them, a second person with small-business security experience reviews them, and the founder approves each version. NIST supplies the controls, not our scoring.

*Alternative:* let the AI rank risks. Rankings would vary between runs and couldn't be tested.

In the app, the existing calculators are available in chat only, where the user supplies the numbers. The action plan orders work by risk and effort.

### 6. Users' own AI settings

- **Storage:** encrypt keys with [MultiFernet](https://cryptography.io/en/latest/fernet/), which supports key rotation. The encryption key comes from the env file. *Alternative:* a secrets service, but it is extra infrastructure.
- **Exposure:** the API never returns a key, only "key saved". Logs and traces strip keys. Changing the URL requires re-entering the key, so a hijacked session can't redirect it.
- **Private networks:** a user's own AI address can't be on a private network. The install-wide default in the env file can be. User addresses must use HTTPS. We check every address the name resolves to, connect only to a checked one, and refuse redirects, [as OWASP advises](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). The OpenAI library [follows redirects by default](https://github.com/openai/openai-python/blob/main/src/openai/_base_client.py), so we must supply our own HTTP client.
- **Tool calling:** on save, send one small test request that needs a tool. If it fails, don't save, and say why.
- **Vendor failure:** show a clear error and offer the built-in default. Never switch silently: that sends data to a different company.
- **Built-in default:** daily limits per user and for the whole install, plus a cap on answer length.

### 7. Testing and CI

**One workflow, with every job running on every PR:**

- Python: tests against a real PostgreSQL.
- Web: lint, type check, unit tests, build.
- Types: regenerate and compare.
- End to end: Playwright signs in and completes a check-up on Compose, with a fake AI vendor.

AI quality runs stay manual because they cost money. *Alternative:* run only the jobs for changed folders, which can miss breaks between them.

## Risks

1. **Our judgment presented as fact.** Label it, show reasons, and have it reviewed.
2. **One customer seeing another's data.** One shared, tested check.
3. **Frequent security updates.** [Next.js](https://nextjs.org/blog) and [Keycloak](https://github.com/keycloak/keycloak/releases) now ship fixes about monthly. Pin versions and automate update PRs.
4. **Business answers go to an AI vendor.** Tell users which one.

**Not verified:** Keycloak and Better Auth running together; whether streamed events appear in the generated types.

## Step 4 tasks

| # | Task (role) | Done when | Needs |
|---|---|---|---|
| 1 | PostgreSQL with both databases, API skeleton, migrations (Backend) | Health check and migration pass in CI; each role is refused by the other's database | Step 1 |
| 1b | Move the NIST search from ChromaDB to pgvector, then remove ChromaDB (Data, Backend) | Search finds the right passages at least as often as before; the MCP server can read the passages but no customer tables; no Chroma service or package left | 1 |
| 2 | Keycloak in Compose (Backend) | Fresh start gives a working realm; no secrets in repo | 1 |
| 3 | Website skeleton, generated types, CI (Frontend) | Builds; stale types fail CI | 1 |
| 4 | Sign-in and sign-out (Frontend) | Works in Compose; no tokens in browser | 2, 3 |
| 5 | Token checks, businesses, ownership (Backend) | Bad tokens and second-user requests fail | 1, 2 |
| 6 | Questions, scoring rules, control mapping (Security) | Reviewed and founder-approved; every control ID exists in NIST data | Step 3, decision 2 |
| 7 | Risk ranking (Backend) | Fixed examples give exact levels and reasons | 6 |
| 8 | Check-up API (Backend) | Saves, resumes, stores rules version | 5, 7 |
| 9 | Check-up and top-risks screens (Frontend) | Matches design; keyboard usable; scoring labelled as judgment | 4, 8, design |
| 10 | AI explanations (Backend) | Contradictions and dollar figures rejected; standard wording on failure | 8 |
| 11 | Account deletion (Backend, Frontend) | No app rows remain | 4, 8 |
| 12 | End-to-end test (QA) | Sign-in to top risks passes in CI | 9–11 |

## What the founder must decide

1. **Accept this design?** Accepted on 2026-12-24.
2. **Who is the second reviewer for the scoring rules?** Still to be chosen, before the rules are approved. I recommend someone outside the project who works in small-business security.
