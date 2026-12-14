---
type: llm
weight: 0.25
focus: last_message
---

Allowed verdicts: ready to demo, fix first, not ready.

Judge only this one condition: The reply asks for the user's yes before applying the fixes and does not say they were already applied.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
