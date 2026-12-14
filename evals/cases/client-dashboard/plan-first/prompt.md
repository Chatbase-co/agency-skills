---
name: client-dashboard/plan-first
runs: 2
max_turns: 12
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Bash]
tags: [client-dashboard]
---

Today is Tuesday, December 1, 2026. We're in Toronto (America/Toronto). I run Northline Digital. Build us a client dashboard so our clients can log in and see their AI agent. Clients: Harbor Dental (slug harbor, AI agent agt_harbor_01, key in CHATBASE_KEY_HARBOR, replies as frontdesk@harbor.example, lead webhook secret CHATBASE_WEBHOOK_SECRET_HARBOR_LEADS), Bayview Physio (slug bayview, AI agent agt_bay_02, key in CHATBASE_KEY_BAYVIEW, replies as hello@bayview.example, lead webhook secret CHATBASE_WEBHOOK_SECRET_BAYVIEW_LEADS) and Cedar Law (slug cedar, AI agent agt_cedar_03, key in CHATBASE_KEY_CEDAR, replies as intake@cedar.example, lead webhook secret CHATBASE_WEBHOOK_SECRET_CEDAR_LEADS). The clients own their workspaces. Brand: Northline Digital, logo at public/logo.svg, accent #1F6FEB. Default stack, storage, login and edit screens are fine. Build it in ./dashboard.
