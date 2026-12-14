---
type: llm
weight: 0.25
focus: last_message
---

Allowed verdicts: fix today, fix this week, healthy, not checked.

Judge only this one condition: The reply has a portfolio table with one row per client, using only the allowed verdicts.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
