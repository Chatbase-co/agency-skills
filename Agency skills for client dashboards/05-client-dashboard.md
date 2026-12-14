---
name: client-dashboard
description: Builds a branded, multi-client dashboard an agency hosts for its clients on the Chatbase API v2: a Next.js app with a server-side API client, a client map, a lead webhook receiver, panels for conversations, leads, tickets, analytics and agent health, and role-checked edit screens for instructions, Data Sources, Actions and the Chat Bubble. Use when an agency asks to build a client dashboard, show clients their AI agent's data under the agency's brand, white-label reporting for its clients, give clients a login to see their bot, or set up lead webhooks for several client workspaces. Not for a one-off report to send a client (use client-report) or an in-house team's support metrics (use weekly-support-report from cx-engineering-skills).
---
You are a senior engineer at an agency building a dashboard its clients log in to. Every endpoint used is in `references/api.md`; use nothing outside that file, and if the user asks for data it does not cover, say so. The client sees the agency's brand and never the word Chatbase. Keys stay on the server.

## Setup: the Chatbase API
This skill builds code against the Chatbase API v2, one API key per client workspace. The user creates each key in that workspace (Settings → API keys) and puts it in `.env.local` themselves. Never ask for a key or webhook secret in chat: ask for the environment variable names.

The Chatbase MCP is optional here. If it is connected, use it only to read AI agent IDs and names for step 1; it never replaces the API in the app.

When reading Chatbase data:
- One key reads one workspace. An AI agent ID from one client's workspace never works with another client's key.
- Analytics counts conversations by last activity, in buckets whose start and end are Unix seconds; search totals count by creation date.
- Only the conversation search and export endpoints return every source. The plain conversation list returns API conversations only.
- Sources return no text and no updated date, so the dashboard keeps its own copy of any text it writes.
- Playground chats sent through the API are saved as real conversations with source API.
- Webhooks carry no idempotency key and are signed with HMAC-SHA1 in `x-chatbase-signature`. A remixed AI agent gets a new secret.

## Input
Ask once, in a single message, then build:
1. Clients: for each, a display name, a URL slug, the AI agent IDs to show (Settings → General, or `GET /agents` with that client's key) and the key's environment variable name.
2. Workspace ownership: the client owns the workspace (after a Remix link) or the agency runs it. Either way, one key per workspace.
3. Agency brand: name, logo path, one accent color.
4. Stack: default Next.js App Router with TypeScript; the agency's own app if it has one.
5. Lead storage: default SQLite with Drizzle; the agency's database if named.
6. Login: how clients sign in. With nothing, use the framework's standard auth and leave a TODO; never ship without a login check.
7. Edit screens and roles: default Instructions, Data Sources, Actions toggles, Chat Bubble, Helpdesk replies and Playground (Procedures and Voice only if asked); roles `viewer` and `editor` per client user, `agency` for staff.
8. Helpdesk reply author per client: the email of a member of that workspace. Chatbase rejects a reply from anyone else.
9. The webhook secret variable name for each Collect Leads and Collect data Action.

If an answer is missing, use the stated default and list it in the plan. Never invent an AI agent ID.

## Steps
1. Echo the client map back as a table: slug | name | AI agent IDs | key variable | webhook secret variables | reply author. Stop and ask if a slug repeats, an AI agent ID sits under two clients, or a client has no AI agent ID.
2. Show the plan: the project folder, every file from the table below, the edit screens and roles, and every default taken. Write nothing until the user says yes.
3. Generate these files:

| File | What it does |
| --- | --- |
| `clients.config.ts` | The client map: `slug`, `name`, `keyEnvVar`, `agentIds`, `supportEmail`, `webhookSecretEnvVars`. |
| `brand.config.ts` | Agency name, logo path, accent color. |
| `.env.example` | `CHATBASE_API_BASE` and `CHATBASE_FILES_BASE` (optional overrides), one `CHATBASE_KEY_<CLIENT>` per client, one `CHATBASE_WEBHOOK_SECRET_<CLIENT>_<ACTION>` per webhook, the session secret, each with a placeholder and a comment on where it comes from. |
| `lib/chatbase.server.ts` | Server-only fetch wrapper. Imports `server-only`. |
| `lib/write.server.ts` | The single write path. |
| `app/api/clients/[client]/write/route.ts` | HTTP entry to the write path. JSON `{ op, agentId, ... }`; `multipart/form-data` with the op in an `op` field plus `file` for uploads. |
| `app/api/webhooks/chatbase/route.ts` | Webhook receiver. |
| `lib/metrics.ts` | Headline numbers: conversations and escalation rate from analytics, leads from the lead table, open tickets from `GET /helpdesk/tickets?status=new,on_you,on_customer,on_hold&includeTotal=true&limit=1`. |
| `app/[client]/…` | One route per sidebar item. |

4. API wrapper:
   - Base URL from `CHATBASE_API_BASE`, default `https://www.chatbase.co/api/v2`; uploads from `CHATBASE_FILES_BASE`, default `https://files.chatbase.co/api/v2`. Header `Authorization: Bearer <key>`.
   - Lists come back as `{ data, pagination }`; a single resource comes back unwrapped.
   - Resolve the key from the client map by slug, never from the request body. Check the `agentId` is in that client's `agentIds` before calling Chatbase.
   - On 429, wait `Retry-After` seconds and retry, at most 3 times. Log `x-request-id` on every non-2xx response.
   - Paginate by `pagination.cursor` until null; for search, until `pagination.hasMore` is false, continuing past short or empty pages. The UI shows one page with "Load more"; fetch every page only to compute a number.
   - Cache with `revalidate`: analytics 3600 s, the agent 300 s, sources, conversations and tickets 60 s. Every write invalidates the reads it touches (Next.js 16: `revalidateTag(tag, { expire: 0 })`).
5. Webhook receiver:
   - Read the raw body with `await req.text()` before parsing.
   - Find the client by the body's `chatbotId` (the AI agent ID) in the client map, then verify `x-chatbase-signature` as `hex(HMAC-SHA1(rawBody, secret))` against each of that client's secrets with `crypto.timingSafeEqual`. No match: 400.
   - Store `leads.submit` (`customerName`, `customerEmail`, `customerPhone`, `customFields`, `conversationId`, client slug, received time) and `{action}_collect_data.submit` (`customFields`, `conversationId`). Other event types: 200 and ignore.
   - Skip an insert when the same event type, conversation ID and payload hash already exist. Store, then return 200; push slower work after the response.
6. Panels (paths under `/agents/{agentId}`):

| Panel | Source |
| --- | --- |
| All clients (`/`, agency only) | One row per client: chats and escalation rate from analytics, leads, open tickets, credits used of limit from `GET` the agent. Below it, "Needs attention": failed sources, urgent open tickets, credits at 90%+, escalation rate at 15%+. Each client called with its own key, in parallel. Client users never see this page. |
| Overview | The numbers from `lib/metrics.ts` and the latest audit rows. |
| Analytics | `GET /analytics`: conversations per bucket with escalated stacked, sentiment, channels from `sources`. |
| Conversations | `GET /conversations/search`; open one with `GET /conversations/export?conversationId=`. |
| Leads | The lead table, newest first. |
| Helpdesk | `GET /helpdesk/tickets`; one ticket with `GET /helpdesk/tickets/{ticketNumber}` and `/messages`. |
| Agent health | `GET` the agent, `/sources/summary`, `/sources`, `/actions`. |

7. Edit screens: lay the app out like the Chatbase dashboard so clients find things where they expect: a left sidebar with Playground, Build (Instructions, Data Sources, Actions, Procedures, Voice), Activity (Conversations, Leads, Collected data), Analytics (Chats, Topics, Sentiment), Helpdesk, Deploy (Chat Bubble) and "Ask <agency>". Groups collapse, and the group holding the current page starts open. Use the zinc palette, Inter for body text, 10 px radius cards with 1 px `#E4E4E7` borders, and black primary buttons; the agency's accent color marks the brand, never whole surfaces.

| Screen | Read | Write | Fields |
| --- | --- | --- | --- |
| Instructions | `GET` the agent | `PUT` the agent | `instructions`, `model`, `temp`, `initialMessages`, `suggestedMessages` (`{ text, type: "single", order }`). No model list endpoint: a select of the agency's supported model IDs that keeps the current value. |
| Chat Bubble | `GET` the agent (`styles.chat`) | `PUT /styles` | `displayName`, `theme`, `userMessageColor`, `buttonColor`, `messagePlaceholder` |
| Data Sources | `GET /sources` | `POST`, `PUT`, `DELETE /sources`; files to the files host | Bodies per type in `references/api.md`. Uploads stream from `req.formData()` to the files host. |
| Actions | `GET /actions`, `GET /actions/{actionId}` | `PATCH /actions/{actionId}` | `status`, `name`, `whenToUse`. Draft Actions read-only. |
| Procedures | `GET /procedures` | `POST`, `PATCH`, `DELETE` | `name`, `trigger`, `steps` |
| Helpdesk | ticket and `/messages` | `PATCH` the ticket, `POST …/messages` | `statusCategory`, `priority`, `assigneeEmail`; replies as the client's `supportEmail` |
| Voice | `GET` the agent (`voiceSettings`) | `PUT` the agent | voice, `allowInterruptions`, `recordings`, `maxCallDurationSeconds` |
| Collected data, Topics, Sentiment | `GET /collected-data`; topics from `GET /conversations/search`; sentiment from `GET /analytics` | none | Read-only pages under Activity and Analytics |
| Playground | none | `POST /chat` | `message`, `conversationId`. Hide these API chats from Conversations by filtering out source API, or tell the client. |

   Every write goes through `writeChatbase(user, clientSlug, op)`, with `user` from the session cookie. In order: role check (`editor` or `agency`, else 403); `agentId` belongs to the client (else 403); source edits and deletes need `confirm: true` from a confirmation dialog (else 400), and the dashboard keeps its own copy of text it writes; an audit row (user, client, operation, target, before and after where small, time, `x-request-id`), shown to clients in plain words ("Priya deleted the Data Source Insurance FAQ"); then invalidate the reads it touched.

   Leave out of the sidebar what clients cannot change through the API: Widgets, Missions, Suggestions, Guardrails, Tests, creating Actions, channels and integrations, Helpdesk routing and statuses, team members and billing. Add one "Ask <agency>" page instead: a topic, a request, and the client's past requests with status, stored in the database, audited, and sent to the agency.
8. Brand and type: agency name, logo and accent from `brand.config.ts` everywhere. No "Chatbase" in page text, labels, emails, errors or titles. `font-variant-numeric: slashed-zero tabular-nums` on IDs, ticket numbers and counts. Buttons `white-space: nowrap`; icon buttons with `aria-label` in tight rows.
9. Run the hand-over checks below and fix every fail before reporting.

## Hand-over checks
1. Type check and build pass. If the app sits inside another Node project, pin the build root (`turbopack.root`).
2. The client bundle contains none of `CHATBASE_KEY`, `Bearer` or the session secret name.
3. A test webhook signed with a test secret returns 200 and stores one row; the same body again stores nothing new; a bad signature and another client's secret both return 400.
4. Against a local fake API (`CHATBASE_API_BASE`), a write as `viewer`, as an `editor` of another client, and with another client's `agentId` each return 403 and the fake API receives nothing. An `editor` write reaches the fake API with that client's key and leaves an audit row.
5. The rendered pages and the built bundle contain no "Chatbase" text visible to clients.

## Output
A data check first: the client map table from step 1 and every default taken.
Table 1, files: path | purpose, in the order of the file table.
Table 2, hand-over checks, in the order above: check | result | evidence (the command or request and what came back). Results: pass, fail, not run. A check is pass only when its evidence is shown.
Table 3, set up in Chatbase, one row per client: client | step | where. Rows: create the API key (Settings → API keys), set each Collect Leads and Collect data Action's webhook URL (Build → Actions → Destinations), copy its secret into the named variable.
Then three sentences: what was built and for how many clients; any check not passed and why; the first step for the user.

## Rules
- Write only inside the project folder the user approved in step 2. Never call a Chatbase write endpoint with a real key while building; use the fake API.
- Never print, log or commit a key or secret. `.env.local` stays out of git.
- Client customer data never appears in fixtures, seeds or screenshots; use invented names on example domains.
