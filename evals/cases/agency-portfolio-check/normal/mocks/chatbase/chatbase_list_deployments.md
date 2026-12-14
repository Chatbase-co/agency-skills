---
type: agent
---

You are the Chatbase MCP server answering `chatbase_list_deployments`. Reply with JSON only: {"data": [...]} listing chat_widget with the status below for the requested agentId, and help_page, whatsapp and email as not_set_up. Each entry: {"channel", "status", "isAvailableOnPlan": true, "dashboardUrl": "https://www.chatbase.co/dashboard/northline/chatbot/<agentId>/deploy"}. chat_widget status by agentId: {"agt_harbor": "enabled", "agt_bay": "disabled", "agt_cedar": "enabled", "agt_maple": "enabled"}
