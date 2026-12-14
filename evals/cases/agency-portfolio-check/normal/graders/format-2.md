---
type: llm
weight: 0.25
focus: last_message
---

Allowed verdicts: fix today, fix this week, healthy, not checked.

Judge only this one condition: The reply has an issues table with evidence numbers and a fix for each flag.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
