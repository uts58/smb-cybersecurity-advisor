# 0001: Product architecture

Status: **Proposed**, awaiting the founder. Written 2026-12-24. Nothing here is built yet.

## Summary

A business owner signs in, answers plain questions, and sees their top risks. An action plan, report and chat follow. The proposal:

- Add two programs to this repo: a Next.js website and a Python API. The existing agent, calculators and NIST search stay and run inside the API.
- Keycloak handles passwords and sign-in. PostgreSQL holds the data. Everything runs locally with Docker Compose.
- **Code calculates every dollar figure, ranking and control ID from reviewed data. The AI only explains them.**
- Users can bring their own AI vendor. Their keys are encrypted, and we never show them again.

**The main open problem is data.** The product has no source for loss or likelihood figures, and NIST documents don't supply them in the form we need. We need research and your decision before we show dollars. Other step 4 work can start without it.

```mermaid
flowchart LR
  B[Browser] --> W[Next.js website]
  B -->|sign in| K[Keycloak]
  W --> A[Python API: check-ups, risk calculation, agent]
  W --> P[(PostgreSQL)]
  A --> P
  A --> C[(Chroma: NIST search)]
  A --> V[AI vendor]
  M[MCP server, optional] --> C
  X[Outside AI clients] --> M
```

## Decisions

### 1. Layout and services

**Add `web/` (Next.js) and `api/` (Python) at the top level. Leave existing Python folders in place.** Reviewed questions and risk data go in `content/`.

**The app's agent calls its tools directly as Python functions. The MCP server becomes optional, for outside clients.** A one-time Compose job loads the NIST collection for both.

*Alternative:* keep calling tools over MCP. That adds a service that can fail. It also has no sign-in, so it must never receive customer data.

### 2. API

**Use FastAPI.** It fits the existing Python and has [built-in streaming](https://fastapi.tiangolo.com/tutorial/server-sent-events/) (server-sent events, including over POST). The browser calls only the website, which forwards requests and streams to the API.

**Generate TypeScript types from the API's description with [openapi-typescript](https://openapi-ts.dev/introduction).** CI fails if they are out of date.

*Alternatives:* writing the API in Next.js would split the logic across two languages. Hey API, which FastAPI's docs suggest, says it is still [in initial development](https://heyapi.dev/openapi-ts/get-started). Our choice is in maintenance mode, but it only produces types, so replacing it is cheap.

### 3. Sign-in

**Use Keycloak's authorization code flow with PKCE, run by the Next.js server through [Better Auth](https://www.better-auth.com/docs/plugins/generic-oauth).**

- **Tokens:** kept in PostgreSQL, in a separate schema, with [`encryptOAuthTokens`](https://www.better-auth.com/docs/reference/options) turned on (it is off by default). The browser gets only an HttpOnly, SameSite session cookie. Requests that change data also check their origin.
- **API checks:** signature (RS256 only), issuer, expiry and audience, using Keycloak's public keys. Keycloak needs an [audience mapper](https://www.keycloak.org/docs/latest/server_admin/#_audience_hardcoded) for this.
- **Realm:** a JSON file in the repo, with the client secret as an environment placeholder. Keycloak [skips the import if the realm exists](https://www.keycloak.org/server/importExport), so later changes need a documented update step.
- **Local use:** Keycloak has a fixed public address plus [internal access for containers](https://www.keycloak.org/server/hostname). A mail catcher receives verification emails. The website uses port 3100; Langfuse has 3000.

*Alternative:* Auth.js. It is [now part of Better Auth](https://better-auth.com/blog/authjs-joins-better-auth), and version 5 never left beta.

### 4. Data

| Table | Holds |
|---|---|
| users | Keycloak ID, email |
| businesses | name, industry, size, revenue |
| memberships | user, business, role |
| checkups, answers | question-set version and answers |
| results | inputs, figures, and data version used |
| plans, plan_items | step 5 |
| chats, messages | step 5 |
| user_ai_settings, ai_usage | step 5 settings; daily counts |

**Use SQLAlchemy with Alembic migrations.** *Alternative:* a TypeScript tool such as Prisma, but the API owns this data.

**Ownership:** each business record carries a business ID, and all access goes through one shared check that the signed-in user is a member. Others get "not found". A CI test tries every route as a second user. *Alternative:* PostgreSQL row-level security. It is a good second barrier, but more setup; revisit it with IT provider accounts.

**IT providers later:** `memberships` already allows one user to have several businesses. For now each user gets one.

**Deletion:** deleting an account removes all its rows, including sessions and keys, then sends the user to Keycloak's own [delete-account step](https://www.keycloak.org/docs/latest/server_admin/#enabling-the-delete-account-capability), which must be enabled. Langfuse currently records full chats, so tracing must be off, or exclude content, for real users.

### 5. Risk results

**I agree that code, not AI, should produce the figures.** But calculated is not the same as correct: every figure needs a range, a source and a date.

| Code and reviewed data | AI |
|---|---|
| Questions, scoring, ranking | Plain-language explanation |
| Loss and likelihood ranges | Answers to follow-up questions |
| NIST control IDs, plan costs | Report wording |

The AI receives finished results. We reject its text if it contains a dollar figure or control ID that isn't in them, and show standard wording instead.

*Alternative:* let the AI estimate. Its figures would vary between runs and couldn't be tested.

**Where figures come from is an open research task.** Two candidates show why:

- Verizon's [2026 Breach Impact Study](https://www.verizon.com/business/resources/reports/2026-breach-impact-study-dbir.pdf) puts the median insurance claim at about $38,000 for businesses under $25 million revenue.
- Cyentia's [IRIS 2025](https://www.cyentia.com/wp-content/uploads/2026/03/IRIS-2025.pdf) puts the median loss at $357,000 for firms under $100 million.

They measure different groups, and differ ninefold. I found no likelihood by incident type for small firms. How much each answer changes a risk will be expert judgment, labelled as such. Until this is settled, results show high, medium or low.

### 6. Users' own AI settings

- **Storage:** encrypt keys with [MultiFernet](https://cryptography.io/en/latest/fernet/), which supports key rotation. The encryption key comes from the env file; the API won't start without it. *Alternative:* a secrets service, which is extra infrastructure.
- **Exposure:** the API never returns a key, only "key saved". Logs and traces strip keys. Changing the URL requires re-entering the key, so a hijacked session can't redirect it.
- **Internal addresses:** require HTTPS, check every address the name resolves to, connect only to a checked address, and refuse redirects, [as OWASP advises](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). The OpenAI library [follows redirects by default](https://github.com/openai/openai-python/blob/main/src/openai/_base_client.py), so we must supply our own HTTP client.
- **Tool calling:** on save, send one small test request that needs a tool. If it fails, don't save, and say why.
- **Vendor failure:** show a clear error and offer the built-in default. Never switch silently, because that sends data to a different company at our cost.
- **Built-in default:** daily limits per user and for the whole install, plus a cap on answer length.

### 7. Testing and CI

**One workflow, with every job running on every PR:**

- Python: tests against a real PostgreSQL.
- Web: lint, type check, unit tests, build.
- Types: regenerate and compare.
- End to end: Playwright signs in and completes a check-up on Compose, with a fake AI vendor.

AI quality runs stay manual because they cost money. *Alternative:* run only the jobs for changed folders. Faster, but it can miss breaks between the two halves.

## Risks

1. **Weak figures presented as fact.** Show ranges and sources, or no dollars.
2. **One customer seeing another's data.** One shared, tested check.
3. **Frequent security updates.** [Next.js](https://nextjs.org/blog) and [Keycloak](https://github.com/keycloak/keycloak/releases) now ship fixes about monthly. Pin versions and automate update PRs.
4. **Business answers go to an AI vendor.** Tell users which one.

**Not verified:** the Keycloak and Better Auth setup has not been run together; whether streamed events appear in the generated types; how to link straight to Keycloak's delete step; reuse terms for the loss reports.

## Step 4 tasks

| # | Task (role) | Done when | Needs |
|---|---|---|---|
| 1 | API skeleton, PostgreSQL, migrations (Backend) | Health check and migration pass in CI | Step 1 |
| 2 | Keycloak in Compose (Backend) | Fresh start gives a working realm; no secrets in repo | – |
| 3 | Website skeleton, generated types, CI (Frontend) | Builds; stale types fail CI | 1 |
| 4 | Sign-in and sign-out (Frontend) | Works in Compose; no tokens in browser | 2, 3 |
| 5 | Token checks, businesses, ownership (Backend) | Bad tokens and second-user requests fail | 1, 2 |
| 6 | Loss and likelihood research (Security) | Each figure has range, source, date, reuse terms | Decision 2 |
| 7 | Questions and risk mapping (Security) | Founder-reviewed; every control ID exists in NIST data | Step 3 |
| 8 | Risk calculation (Backend) | Fixed examples give exact results; works without dollars | 7 |
| 9 | Check-up API (Backend) | Saves, resumes, stores data version | 5, 8 |
| 10 | Check-up and top-risks screens (Frontend) | Matches design; keyboard usable | 4, 9, design |
| 11 | AI explanations (Backend) | Invented figures rejected; standard wording on failure | 9 |
| 12 | Account deletion (Backend, Frontend) | No rows remain | 4, 9 |
| 13 | End-to-end test (QA) | Sign-in to top risks passes in CI | 10–12 |

## What the founder must decide

1. **Accept this design?** I recommend yes.
2. **May dollar figures use cited non-NIST sources?** I recommend yes, for figures only. All security guidance stays NIST. Otherwise there are no dollar amounts.
3. **If the research isn't ready, may step 4 ship with high, medium and low?** I recommend yes.
