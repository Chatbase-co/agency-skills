# Chatbase API v2: the endpoints a client dashboard uses

Checked against the Chatbase docs repo and OpenAPI spec on 2026-12-14. Full reference: https://www.chatbase.co/docs/api-reference/v2/overview

Base URL `https://www.chatbase.co/api/v2`. Every request: `Authorization: Bearer <API key>`. API v2 needs the Basic plan or higher on the workspace.

## Reads

| Endpoint | Use | Key parameters |
| --- | --- | --- |
| `GET /agents` | List the AI agents a key can read | `cursor`, `limit` |
| `GET /agents/{agentId}` | Health panel | Returns `status`, `lastTrainedAt`, `lastMessageAt`, `creditsUsed`, `creditLimit`, `name`, `model` |
| `GET /agents/{agentId}/analytics` | KPI tiles and charts | `startDate`, `endDate` (`YYYY-MM-DD` or ISO 8601; default last 7 days), `timeZone` (IANA). Returns 7 `buckets` (`conversations`, `messages`, `positive`, `neutral`, `negative`, `escalated`, `thumbsUp`, `thumbsDown`, `ticketsByStatus`, `procedures`, `tools`, `actionTypes`) plus `sources`, `toolsUsed`, `countries`, `confidence`, `conversationsByHour`, `creditsByDay`. Scoped keys need `analytics:read`. |
| `GET /agents/{agentId}/conversations/search` | Conversation list, escalations, per-user history | `query`, `source`, `sentiment`, `topic`, `userId`, `activityState`, `feedback`, `escalated=true`, `actionType`, `tool`, `toolOutcome`, `startDate`, `endDate`, `updatedAfter`, `updatedBefore`, `limit` (1 to 25), `cursor`. All sources. Last 12 months. 10 searches per second per account. Scoped keys need `chatlogs:export`. |
| `GET /agents/{agentId}/conversations/export` | Transcripts | `conversationId`, `include` (`messages`, the default, returns transcripts; `summary` leaves them out for cheap triage), `source`, `startDate`, `endDate`, `limit` (1 to 20), `cursor`. All sources. |
| `GET /agents/{agentId}/collected-data` | Collect data Action submissions | `actionId`, `startDate`, `endDate`, `limit` (1 to 100), `cursor`. No `pagination.total`; the last page can be empty. Scoped keys need `leads:read`. |
| `GET /agents/{agentId}/helpdesk/tickets` | Tickets | `status` (`new`, `on_you`, `on_customer`, `on_hold`, `closed`, `cancelled`), `channel`, `priority`, `assigneeId`, `teamId`, `createdAfter`, `createdBefore`, `sortBy`, `order`, `includeTotal`, `includeMessages`, `limit` (1 to 100), `cursor`. Helpdesk must be on for the AI agent. |
| `POST /agents/{agentId}/helpdesk/tickets/search` | Free-text ticket search | Body `{ "query": "...", "limit": 20 }` (`limit` 1 to 50). Ranked, not paginated. |
| `GET /agents/{agentId}/helpdesk/tickets/{ticketNumber}` | One ticket with its current status and priority | `ticketNumber` is per AI agent. |
| `GET /agents/{agentId}/helpdesk/tickets/{ticketNumber}/messages` | A ticket thread | |
| `GET /agents/{agentId}/sources/summary` | Source counts and sizes | Includes a flag when a retrain is needed. |
| `GET /agents/{agentId}/sources` | Source list and status | Status `untrained`, `trained`, `updated`, `failed`, `toBeDeleted`. |
| `GET /agents/{agentId}/actions` | Action list | `id`, `name`, `type`, `status`, `procedureOnly`. No `whenToUse`. |
| `GET /agents/{agentId}/actions/{actionId}` | One Action with its settings | Use it to show `whenToUse` before an edit. |
| `GET /agents/{agentId}/sources/{sourceId}` | One source's status | Returns metadata and status, not the source's text. |
| `GET /agents/{agentId}/procedures` | Procedure list | `id`, `name`, `status`, `trigger`. |

## Response shapes

Lists return `{ data, pagination: { cursor, hasMore, total? } }`. `GET` of one agent, source, Action or ticket returns the object unwrapped. `POST /chat` is the exception: it wraps its reply in `data`.

Timestamps: conversations, collected data and analytics buckets use Unix seconds (multiply by 1000 for a JavaScript `Date`); agents, sources, tickets and ticket messages use ISO 8601 strings.

| Item | Fields a dashboard uses |
| --- | --- |
| Agent | `id`, `name`, `instructions`, `model`, `temp`, `initialMessages` (strings), `suggestedMessages` (objects `{ text, type: "single", order }`), `styles.chat`, `status`, `lastTrainedAt`, `lastMessageAt`, `creditsUsed`, `creditLimit` |
| Conversation (search) | `id`, `title`, `source`, `sentiment` (`positive`, `neutral`, `negative`), `topics`, `status` (`ongoing`, `ended`, `taken_over`, `paused`), `createdAt`, `updatedAt`, `snippet` |
| Conversation (export) | The same, plus `messages[]`: `{ id, role, parts[], createdAt, feedback }`; text is in `parts` of type `text` |
| Ticket | `ticketNumber`, `subject`, `statusCategory`, `priority`, `channel`, `customer: { name, email, phoneNumber }`, `conversationId`, `createdAt`, `updatedAt`, `lastMessageAt` |
| Ticket message | `id`, `type`, `sender: { type, name, email }`, `content` (Markdown), `contentText`, `createdAt` |
| Source | `id`, `type` (`link`, `file`, `qna`, `text`, `notionPage`), `name`, `size`, `status`, `createdAt`. No text content. |
| Action (list) | `id`, `name`, `type`, `status`, `procedureOnly` |
| Collected data | `id`, `conversationId`, `actionId`, `actionName`, `customFields`, `createdAt` |

Conversation `source` values, for the search `source` filter (include the ones to show): `Widget or Iframe`, `Iframe`, `Center stage`, `Search`, `Chatbase site`, `Agent page`, `WhatsApp`, `Messenger`, `Instagram`, `Slack`, `Microsoft Teams`, `Email`, `Phone`, `SMS`, `Zendesk`, `Zendesk Messaging`, `Salesforce`, `Android SDK`, `iOS SDK`, `Playground`, `Action preview`, `Qna preview`, `Zapier import`, `Unspecified`, `API`. Leaving out `API` hides test chats and any real API conversations.

Errors: `{ error: { code, message } }`, with the HTTP status.

Do not use for dashboards: `GET /agents/{agentId}/conversations` and `GET /agents/{agentId}/users/{userId}/conversations`. They return API-created conversations only.

There is no API endpoint that lists Collect Leads submissions. Capture them with the `leads.submit` webhook.

## Writes (client edit screens)

| Endpoint | Body | Notes |
| --- | --- | --- |
| `PUT /agents/{agentId}` | Any of `name`, `instructions`, `channelInstructions`, `model`, `temp`, `suggestedMessages`, `initialMessages`, `creditLimit`, `allowedDomains`, `blockedCountries`, `notificationsSettings`, `ipRateLimits`, `spamSettings`, `voiceSettings` | Send only the fields that changed. |
| `PUT /agents/{agentId}/styles` | `{ styles: { chat: { theme, buttonColor, headerColor, userMessageColor, displayName, messagePlaceholder, alignChatButton, footer, showFeedback, ... } } }` | |
| `POST /agents/{agentId}/sources` | One of: `{ type: "text", name, content }`, `{ type: "qna", name, questions: string[], answer }`, `{ type: "link", url, linkType: "individual" \| "sitemap" \| "crawl", excludePaths?, includeOnlyPaths?, slowScraping? }` | Returns the new source (`status: "untrained"`). Notion sources can't be created or updated by API. |
| `POST https://files.chatbase.co/api/v2/agents/{agentId}/sources` | `multipart/form-data` with `name` and `file` | File sources only. |
| `PUT /agents/{agentId}/sources/{sourceId}` | Text: `{ name?, content? }`. Q&A: `{ name?, questions?, answer? }`. Link: `{ excludePaths?, includeOnlyPaths?, slowScraping? }` | Overwrites and retrains. Returns `409 SOURCE_IS_TRAINING` while the source is training. |
| `PUT https://files.chatbase.co/api/v2/agents/{agentId}/sources/{sourceId}` | `multipart/form-data` with `name?` and `file?` | Replaces or renames a file source. |
| `DELETE /agents/{agentId}/sources/{sourceId}` | none | Permanent and immediate. The restore endpoint is a deprecated no-op. |
| `PATCH /agents/{agentId}/actions/{actionId}` | Any of `name`, `status` (`enabled` or `disabled`), `whenToUse`, `procedureOnly`, `channels`, `fields` | There is no create endpoint for Actions. Show Actions in `draft` as read-only. |
| `POST /agents/{agentId}/procedures`, `PATCH` / `DELETE /agents/{agentId}/procedures/{procedureId}` | `name`, `trigger`, `steps` | |
| `PATCH /agents/{agentId}/helpdesk/tickets/{ticketNumber}` | Any of `statusId` or `statusCategory`, `priority`, `assigneeId` or `assigneeEmail`, `teamId` | |
| `POST /agents/{agentId}/helpdesk/tickets/{ticketNumber}/messages` | `{ type: "reply", content, authorEmail }` | `content` is Markdown. The author must be a member of the workspace. A 201 means recorded; delivery is asynchronous. |
| `POST /agents/{agentId}/chat` | `{ message, conversationId?, stream? }` | Returns `{ data: { id, role, parts, metadata: { conversationId } } }`; the reply text is in the `parts` of type `text`. Creates a real conversation with source `API`, so test chats show up in conversation lists. |

Source status after a write: `untrained` → `trained` or `failed`; an edit shows `updated` until it is live. Poll `GET /sources/{sourceId}`.

## Webhooks

Configured on each Action under **Build > Actions > Destinations** (paid plan). Chatbase shows the secret once when the webhook is created. Remixed AI agents get new secrets. Docs: https://www.chatbase.co/docs/developer-guides/webhooks

Body: `{ eventType, chatbotId, payload }`. `chatbotId` is the AI agent ID.

| `eventType` | `payload` |
| --- | --- |
| `leads.submit` | `conversationId`, `customerEmail`, `customerName`, `customerPhone`, `customFields` (custom fields, plus `utm_*` keys when UTM hidden fields is on) |
| `{action name}_collect_data.submit` | `conversationId`, `customFields` keyed by each field's internal label |
| `{action name}_custom_form.submit` | `conversationId`, `data`, `error` |
| `phone_call.summary` | `conversationId`, `callSummary`, `duration`, `callerNumber`, `calledNumber` |

Signature: header `x-chatbase-signature` = hex HMAC-SHA1 of the raw request body with the webhook secret.

Tickets have no webhook. Poll `GET /helpdesk/tickets?sortBy=updatedAt&order=asc` and keep the last cursor.

## Limits and errors

- 1,000 requests per 10-second sliding window, per API key. Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.
- Over a limit: `429 RATE_LIMIT_TOO_MANY_REQUESTS` with `Retry-After` in seconds.
- Helpdesk attendance and activity: 30 calls per 10 seconds per account.
- Search and analytics cover conversations since the 1st of the month 12 months ago (UTC).
- Every response has `x-request-id`; include it in support requests.
- Cursor reused with changed parameters: `400 VALIDATION_CURSOR_QUERY_MISMATCH`.
- HIPAA or redacted AI agents: search `query` returns `403 CONVERSATION_SEARCH_UNAVAILABLE`; filters still work.
