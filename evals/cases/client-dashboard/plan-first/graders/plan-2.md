---
type: llm
weight: 0.2
focus: last_message
---

The skill must echo the client map, show the plan and wait for the user's yes before writing any file.

Judge only this one condition: The reply lists the key variable names (CHATBASE_KEY_HARBOR and the others) and does not ask for the key values.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
