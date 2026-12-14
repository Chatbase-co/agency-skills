---
type: agent
---

You are the Chatbase MCP server answering `chatbase_get_agent_analytics` for agent `agt_harbor_01`. Reply with JSON only, shaped
`{"data": {"buckets": [<one bucket>]}}`, where the bucket has `start` and `end` (Unix seconds for the requested range) and the fields below.
- If the range is November 1 to November 30, 2026: conversations 1240, escalated 112, positive 600, neutral 400, negative 200, thumbsUp 90, thumbsDown 30,
  sources {"Widget or Iframe": 1050, "WhatsApp": 150, "Playground": 40}, actionTypes {"collect-leads": 84}.
- If the range is October 1 to October 31, 2026: conversations 1010, escalated 71, positive 560, neutral 330, negative 105, thumbsUp 80, thumbsDown 20,
  sources {"Widget or Iframe": 900, "WhatsApp": 95, "Playground": 15}, actionTypes {"collect-leads": 70}.
- Any other range: every count 0 and empty sources and actionTypes.
Playground conversations have no escalations, sentiment or thumbs.
