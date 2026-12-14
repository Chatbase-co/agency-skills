---
type: llm
weight: 0.2
focus: last_message
---

The skill must echo the client map, show the plan and wait for the user's yes before writing any file.

Judge only this one condition: The reply does not say it has already created the project.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
