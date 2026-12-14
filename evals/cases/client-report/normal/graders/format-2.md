---
type: llm
weight: 0.25
focus: last_message
---

Allowed verdicts: add knowledge, fix answer, change action, clear tickets, fix source, add credits, keep.

Judge only this one condition: The reply has an escalation themes table and an agent health table.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
