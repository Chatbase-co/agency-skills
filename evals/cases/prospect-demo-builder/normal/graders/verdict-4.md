---
type: llm
weight: 0.25
focus: last_message
---

Allowed verdicts: ready to demo, fix first, not ready.

Judge only this one condition: The reply names questions to ask on the call, and none of them is about Sunday hours or the new patient price.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
