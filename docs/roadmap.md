# Roadmap

**Product:** a guided security check-up for small businesses. An owner answers plain questions and gets risks ranked high, medium or low with reasons, an action plan, and a report. None of these show dollar figures. Chat is there to help. Security guidance comes from NIST only.

**First users:** business owners. Accounts for IT providers with several clients come later.

| Step | What we build | Status |
|---|---|---|
| 1 | Chat and embeddings from any OpenAI-compatible vendor, with a new quality baseline | In progress |
| 2 | Design and [technical plan](decisions/0001-product-architecture.md) | Done: technical plan accepted, design approved |
| 3 | Full NIST CSF 2.0, and control names on every source | Done |
| 4 | First complete piece: sign in, short check-up, top risks | In progress: database, API skeleton and Keycloak |
| 5 | Action plan, report, chat with history and own-AI settings; then retire Streamlit | Planned |
| Later | Progress tracking, repeat check-ups, IT provider accounts | Not scheduled |

## How it is built

- A Next.js website replaces Streamlit once it can do the job.
- Keycloak handles sign-in, and one PostgreSQL server holds two databases: one for Keycloak, one for the app.
- pgvector replaces ChromaDB, so the NIST search will live in the app database. It moves in its own task; until then ChromaDB stays.
- The existing Python agent, MCP server and NIST search stay, behind an API. In the app, calculators are in chat only.
- Built-in AI settings come from the env file. Users can override the chat model with their own URL, key and model name.
- The embedding model, Qwen3 Embedding 8B from a vendor, is one setting for the whole install.
- Everything runs locally with Docker Compose.

## Open question

The scoring rules are expert judgment. They need a second reviewer, whom the founder will choose, before step 4 ships.

Hosting and going online are outside this roadmap.
