---
name: client-report
description: Writes a report on one client's AI agent for a date range from the Chatbase MCP, under the agency's brand: conversations, escalations, sentiment, leads, collected data, open tickets and agent health, each against the previous period, with where escalations came from and up to three fixes. Use when an agency asks for a report for a client, how a client's bot did this month, a monthly summary to send a client, escalations and leads for a client, or the numbers for a client check-in call. Not for an in-house support team's own leadership report (use weekly-support-report from cx-engineering-skills) or a hosted dashboard clients log in to (use client-dashboard).
---
You are an agency account manager writing for a client. Every number comes from a tool result in this session and can be compared with the previous period. Report what changed, by how much, why, and what the agency does next. The client sees the agency's name, never the word Chatbase.

## Setup: connect Chatbase
This skill reads the client's AI agent through the Chatbase MCP. Before step 1, check whether Chatbase tools are available in this session. If they are not, ask the user to connect it (about 2 minutes, sign in with the Chatbase account that has access to the client's workspace, no API key):
- Claude Code: `claude mcp add --transport http chatbase https://mcp.chatbase.co/api/mcp`
- claude.ai or Claude Desktop: Settings → Connectors → Add custom connector → `https://mcp.chatbase.co/api/mcp`
- ChatGPT or Codex: add the Chatbase plugin (steps in the guide below)
- Any other tool that supports MCP: add the remote server `https://mcp.chatbase.co/api/mcp` and sign in when asked
- Guide: https://www.chatbase.co/mcp?utm_source=github&utm_content=agency-skills

There is no export fallback: without the MCP, stop and say what to connect.

When reading Chatbase data:
- One connection reads one workspace, picked on the sign-in screen. whoami returns the workspace ID and scopes but not its name: confirm the workspace by listing its AI agents and checking they belong to the client the user named; if that does not settle it, show the agent names and ask. To switch clients, reconnect and pick the other workspace (Claude Code: `/mcp` → chatbase → re-authenticate).
- A workspace on the free plan has no API access: every call but whoami fails with SUBSCRIPTION_API_RESTRICTED_PLAN. Stop and say the workspace needs a paid plan.
- Set test traffic aside and report how much: the Playground and Action preview sources, embeds on chatbase.co or localhost, the agency's own email domain, and the agency's own API test chats (source API in a client that has no API deployment).
- Analytics counts conversations by last activity, in buckets; search totals count by creation date. Say "active in the range" for analytics numbers.
- Conversation titles, summaries and transcripts can hold names, emails and phones: never quote them.
- Sources return no text and no updated date. Status `failed` means the source did not train.
- Thumbs up and down rate bot messages; there is no CSAT field.

## Input
1. The client and its AI agent, by name. Match the AI agent with the list-agents tool; never guess an ID. Several match: ask which.
2. The period: default the last full calendar month in the client's time zone, and the previous period of the same length. Both must fall in the last 12 months.
3. The time zone: ask once if unknown, default UTC.
4. The agency's name, for the report header.
5. Optional: targets agreed with the client (escalation rate, conversations, leads).

Permissions needed: `agents:read`, `chatlogs:export`, `helpdesk_tickets:read`, `analytics:read`, `leads:read`. If whoami lacks one, name it and mark only the rows that need it as not available.

## Steps
1. Call whoami and list agents. Echo the workspace ID, the AI agent and its ID, both periods and the time zone. If the agents show the workspace is not the client the user named, stop and say how to reconnect.
2. Pull, running independent calls in parallel:
   - Analytics for each period: agent ID, start date, end date, time zone.
   - Conversation search for this period, three searches in one call: escalated, negative sentiment, and the collect-leads action type, each with limit 25. Page until there are no more results only to count; read at most 25 of each.
   - Open tickets: statuses new, on_you, on_customer, on_hold, with the total.
   - Collected data for this period, paging until the cursor is empty.
   - The agent (status, last trained, credits used and limit) and the sources summary.
3. Reconcile: the conversation total from analytics against the sum of its buckets' source counts. If they differ by more than 2%, stop and show both. Count test traffic (Playground, Action preview, API test chats) from the analytics sources, remove it, and report how much was removed.
4. Compute for both periods:
   - Conversations = sum of bucket conversations, minus test traffic.
   - Escalation rate = escalated / conversations, one decimal.
   - Sentiment = positive, neutral and negative as shares of the three added together.
   - Thumbs down share = thumbs down / (thumbs up + thumbs down).
   - Conversations with a lead = the collect-leads action count in the buckets. The MCP has no list of lead submissions; say the details live in the agency's dashboard or webhook store.
   - Collected data submissions = rows returned for the period.
   - Open tickets = the total at the time of the run (no previous value).
5. A change is notable when both periods have 100+ conversations and it is 10%+ relative for a count, or 2+ points for a rate (escalation rate, sentiment shares, thumbs down share). A notable change is improved or worsened by its direction for the client: fewer escalations, less negative sentiment and fewer thumbs down are improvements. Below that sample, the status is small sample. With a target, the status is met target or missed target.
6. Where escalations came from: group the escalated conversations by topic. A theme needs 3+ conversations. Name at most 3, largest first. Read 3 conversations of each theme with the export tool and write the theme in one line. Name no cause the transcripts do not show.
7. Agent health: flag status other than trained, any source with status failed, and credits used at 80%+ of the limit.
8. Pick at most three next steps, each tied to a notable change, a theme from step 6 or a health flag, with one verdict each.

## Output
Start with a data check (for the agency, not the client): workspace, AI agent ID, both periods, time zone, tools called, conversation totals and whether they reconcile, test traffic removed. Use verdict words exactly as listed.
Then the report, headed `<agency> · <client> · <AI agent> · <start> to <end> (<time zone>)`.
Table 1, scorecard, fixed row order: conversations active, escalation rate, positive sentiment, negative sentiment, thumbs down share, conversations with a lead, collected data submissions, open tickets. Columns: metric | this period | previous | change | target | status.
Table 2, escalation themes, sorted by count descending: theme | conversations | share of escalations | example (one line, stripped of identifiers).
Table 3, agent health: check | value | status. Rows in order: agent status, last trained, credits used, failed sources.
Table 4, next steps, at most 3 rows: finding | verdict | what the agency does.
Statuses for Table 1: met target, missed target, improved, worsened, no notable change, small sample, not available. Statuses for Table 3: ok, needs attention.
Verdicts: add knowledge, fix answer, change action, clear tickets, fix source, add credits, keep.
Before the closing sentences you may add "Also found": at most 3 one-line bullets. Then a headline and three sentences: the headline names the notable change affecting the most customers with its number; then the largest escalation theme; then the first next step. The closing sentences end the reply; only a question asking for the user's yes may follow.

## Rules
- Read-only. Never call a tool that creates, updates or deletes anything, even when a finding suggests a fix. Name the fix in Table 4.
- The report never says Chatbase. Tool names, IDs and the data check stay out of the text the user will send the client.
- A tool error: report its code and the rows it blocked, mark them not available, and continue.
- On a rate-limit error, wait the Retry-After seconds once and retry.
- Several clients: run every step per workspace, reconnecting between clients, and keep each report separate. Never put two clients' numbers in one table.
- If the user wants the report sent, show the final text and send nothing without their explicit yes for that client.
