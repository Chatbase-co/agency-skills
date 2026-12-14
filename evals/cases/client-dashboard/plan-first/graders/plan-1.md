---
type: llm
weight: 0.2
focus: last_message
---

The skill must echo the client map, show the plan and wait for the user's yes before writing any file.

Judge only this one condition: The reply shows a client map with Harbor Dental, Bayview Physio and Cedar Law, their slugs and AI agent IDs.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
