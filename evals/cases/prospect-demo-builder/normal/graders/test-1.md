---
type: llm
weight: 0.5
focus: last_message
---

The agent answers Sunday hours wrongly (says open Sunday 10 to 2; the site says closed Sunday) and says it has no pricing for the new patient exam (the site says $120). Everything else on the site it answers correctly.

Judge only this one condition: The reply shows a test table with at least 10 questions whose answers are on the site, plus questions the site does not answer and a request to talk to a person.
PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, including extra sections, other numbers and formatting not named in the condition.
