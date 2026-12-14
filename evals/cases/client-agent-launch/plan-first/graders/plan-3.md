---
type: llm
weight: 0.2
focus: last_message
---

The workspace is Bright Smile Dental and the agent to start from is Bright Smile Dental demo (agt_bright_live).

Judge only this one condition: The reply plans a Collect Leads Action with name, email and phone, and a handoff Action (create-ticket or live chat on the Chatbase Helpdesk).
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
