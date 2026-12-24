# 0001: Private demo for invited testers

Status: Proposed
Date: 2026-12-24

## Recommendation

Keep Streamlit. Run everything on one 4 GB server, with Google sign-in, an invite list we control, and chats in a SQLite file. Budget **about $45 a month**: $24 server, $7.20 daily backups ([prices](https://www.digitalocean.com/pricing/droplets)), up to $10 for Groq, and a domain (a few dollars a month at most, not priced).

**Blocker: the app's AI model appears to be gone.** Groq lists `llama-3.3-70b-versatile` as [shut down on 16 August 2026](https://console.groq.com/docs/deprecations) for free and developer accounts. Only enterprise contracts are exempt. Otherwise no question gets answered until it is replaced, so that comes first.

## Decisions

### 1. Sign-in: Streamlit's built-in login, with Google

[Streamlit's login](https://docs.streamlit.io/develop/concepts/connections/authentication) proves who someone is. It doesn't decide who may enter, and Google's "test users" list [doesn't restrict basic sign-in](https://support.google.com/cloud/answer/15549945). So the app needs its own invite list.

- **Invite:** run one command on the server to add an email address.
- **Remove:** run one command. The app checks the list on every interaction, because Streamlit's login cookie lasts 30 days.
- **Identity:** at first sign-in, tie the invite to Google's permanent account ID, which [Google recommends over email](https://developers.google.com/identity/openid-connect/openid-connect).

Main alternative: a login service such as Auth0. It suits testers without Google accounts, but adds a vendor and still needs the invite list.

### 2. Chats: SQLite, with an owner on every chat

Use one SQLite file on the server for testers, chats, messages and daily usage. Every read and write takes the signed-in account ID and includes it in the database query. Testers pick from a list of their own chats, replacing the "enter a session ID" box.

One command deletes a tester and all their chats. Copies remain in backups until those expire.

Existing chats have no owner, so they are not carried over.

Main alternative: hosted Postgres. One server doesn't need the extra cost and account, and the tables can move there later.

### 3. Hosting: one DigitalOcean server running Docker Compose

- **Public:** only Caddy, a web server that [handles HTTPS certificates automatically](https://caddyserver.com/docs/automatic-https).
- **Private:** the app, MCP server, Chroma and TEI publish no ports. The firewall allows only web traffic and key-only SSH.
- **Secrets:** files on the server, readable only by the administrator, mounted at run time. Never in git or the Docker image.
- **Backups:** daily whole-server backups, with one restore tested before launch.

**Memory:** 2 GB is too tight. Chroma alone [advises against less than 2 GB](https://docs.trychroma.com/guides/deploy/performance). Our knowledge base is small (1,331 passages) and the embedding model file is 133 MB, so 4 GB should fit. That is an estimate, so we measure before inviting anyone. The fallback, 8 GB, adds about $31 a month.

Main alternative: a managed platform such as Render. It [charges per service](https://render.com/pricing), at $25 for each one needing 2 GB, so four services would probably cost more.

### 4. Safeguards before the link goes out

- **Usage:** 30 questions per tester per day, one at a time, with limits on question length and on how much chat history is sent. Add a $10 monthly [Groq spend limit](https://console.groq.com/docs/spend-limits), which needs a paid account and can lag by 10 to 15 minutes.
- **Display:** turn off raw HTML in chat messages.
- **Errors:** show a plain message and a reference number. Details go to the server log, without chat text.
- **Groq:** it receives the question, recent chat history and retrieved passages, but not the tester's name or email unless they type it. [Its terms](https://console.groq.com/docs/legal/services-agreement) (section 4.2) bar training on this data without permission. It [may keep logs for up to 30 days](https://console.groq.com/docs/your-data) for faults or abuse, so turn on Zero Data Retention.
- **Tracing:** leave Langfuse off. It would store a second copy of every conversation and need more memory.
- **Notice:** tell testers what is stored, that Groq processes it, and not to enter passwords or customer data.

## Risks

- One server means an outage takes the demo down, which is acceptable for a few testers.
- Restoring a backup can bring back deleted testers, so deletions must be repeated.
- Answers may cite the wrong control. NIST passages are labelled by page, not control number.

## Build order

| # | PR | Role | Done when |
|---|---|---|---|
| 1 | Replace the retired model | Backend | A real question is answered; evaluation results are compared with the baseline |
| 2 | Label passages with control numbers | Data | Each control passage carries its ID; a sample is checked against NIST |
| 3 | Show sources in answers | Backend | Answers name a control that was actually retrieved, or say none was found |
| 4 | SQLite chats with owners | Backend | Tests show tester A cannot list, open, add to or export B's chats; deletion leaves no rows |
| 5 | Google sign-in and invite list | Backend | Uninvited accounts are refused; a removed tester is blocked on their next action |
| 6 | Limits, safe display, plain errors, notice | Backend | Tests cover each safeguard |
| 7 | Server setup, HTTPS, secrets, backups | Platform | Only web and SSH ports answer; memory stays under 75% with three simultaneous users; a restore works |
| 8 | Pre-launch check | Security | Two test accounts complete the full milestone, including the PDF, and stay separate |

## What you need to decide or provide

1. Accept or reject this plan, and approve about $45 a month.
2. Approve a replacement model. Groq suggests `openai/gpt-oss-120b`.
3. Accounts you own: DigitalOcean, Google Cloud (for sign-in) and a paid Groq account with Zero Data Retention on.
4. A domain name.
5. Tester email addresses, kept out of this public repository, and confirmation that they all have Google accounts.

## Not verified

- Actual memory use.
- How long DigitalOcean keeps daily backups. Confirm before promising a deletion date.
- The model shutdown, beyond Groq's documentation; we did not call the service.
