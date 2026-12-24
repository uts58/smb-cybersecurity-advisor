# Roadmap

**Product:** a guided security check-up for small businesses. An owner answers plain questions and gets ranked risks in dollars, an action plan within budget, and a report. Chat is there to help. Security guidance comes from NIST only.

**First users:** business owners. Accounts for IT providers with several clients come later.

| Step | What we build | Status |
|---|---|---|
| 1 | Chat and embeddings from any OpenAI-compatible vendor, with a new quality baseline | In progress |
| 2 | Design and [technical plan](decisions/0001-product-architecture.md) | In progress |
| 3 | Full NIST CSF 2.0, and control names on every source | Next |
| 4 | First complete piece: sign in, short check-up, top risks | Planned |
| 5 | Action plan, report, chat with history and own-AI settings; then retire Streamlit | Planned |
| Later | Progress tracking, repeat check-ups, IT provider accounts | Not scheduled |

## How it is built

- A Next.js website replaces Streamlit once it can do the job.
- Keycloak handles sign-in, and PostgreSQL stores the data.
- The existing Python agent, calculators, MCP server and NIST search stay, behind an API.
- Built-in AI settings come from the env file. Users can override the chat model with their own URL, key and model name.
- The embedding model, Qwen3 Embedding 8B from a vendor, is one setting for the whole install.
- Everything runs locally with Docker Compose.

## Open question

The product has no source yet for loss and likelihood figures. Dollar amounts in step 4 depend on that research and on the founder's decisions in the technical plan.

Hosting and going online are outside this roadmap.
