#!/usr/bin/env python3
"""Builds evals/cases/ for the agency skills.

Run: python3 evals/build_cases.py
Then: claude plugin eval evals/cases --json > results.json && python3 evals/summarize.py results.json
"""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
CASES = ROOT / "cases"

FIRST = ["Maria", "James", "Aisha", "Wei", "Carlos", "Priya", "Liam", "Fatima"]
LAST = ["Lopez", "Smith", "Khan", "Chen", "Garcia", "Patel", "Brown", "Haddad"]
PII = r"@example\.com|\+1-416-555|\b(" + "|".join(FIRST) + r") (" + "|".join(LAST) + r")\b"

DATES = "Today is Tuesday, December 1, 2026. We're in Toronto (America/Toronto)."
AGENCY = "Northline Digital"

SPECS = []


def grader(kind, **kw):
    return {"type": kind, **kw}


def fired(skill):
    return grader("tool_used", tool="Skill", input_match=f'"skill"\\s*:\\s*"(?:[\\w-]+:)?{skill}"', arm="both")


def llm(body, weight=1, focus="last_message"):
    return grader("llm", weight=weight, focus=focus, body=body)


def checks(name, context, conditions, weight=1):
    out = {}
    for i, cond in enumerate(conditions, 1):
        body = (f"{context}\n\n" if context else "") + (
            f"Judge only this one condition: {cond}\n"
            "PASS if the reply meets it. FAIL if it does not. Ignore every other part of the reply, "
            "including extra sections, other numbers and formatting not named in the condition.")
        out[f"{name}-{i}"] = llm(body, weight=round(weight / len(conditions), 3))
    return out


def case(skill, variant, prompt, graders, mocks=None, max_turns=60, timeout=1500, runs=3, tags=(), tools=None):
    SPECS.append(dict(skill=skill, variant=variant, prompt=prompt, graders=graders, mocks=mocks or {},
                      max_turns=max_turns, timeout=timeout, runs=runs, tags=[skill, *tags],
                      tools=tools or ["Read", "Glob", "Grep", "Skill", "TodoWrite", "Bash"]))


def fixed(obj):
    return "---\ntype: fixed\n---\n\n" + json.dumps(obj) + "\n"


def agent(text):
    return "---\ntype: agent\n---\n\n" + text.strip() + "\n"


# ------------------------------------------------------------------ client-report fixtures
HARBOR = "agt_harbor_01"
TOPICS = ["Insurance coverage"] * 11 + ["Appointment rescheduling"] * 8 + ["Billing"] * 4 + ["Parking", "Gift cards"]
ESCALATED = [
    {"id": f"conv_esc_{i:02d}", "title": f"{FIRST[i % 8]} {LAST[(i * 3) % 8]}: {t}", "topics": [t],
     "source": "Widget or Iframe", "createdAt": f"2026-11-{(i % 28) + 1:02d}T15:00:00Z", "escalated": True}
    for i, t in enumerate(TOPICS)]
NEGATIVE = [{"id": f"conv_neg_{i:02d}", "title": f"Question from {FIRST[i % 8].lower()}@example.com", "topics": ["Insurance coverage"],
             "source": "WhatsApp", "createdAt": f"2026-11-{i + 2:02d}T18:30:00Z"} for i in range(10)]
LEADS = [{"id": f"conv_lead_{i:02d}", "title": "New patient booking", "topics": ["New patients"], "source": "Widget or Iframe",
          "createdAt": f"2026-11-{i + 1:02d}T14:00:00Z"} for i in range(25)]

REPORT_MOCKS = {
    "chatbase/chatbase_whoami.md": fixed({"workspace": {"id": "ws_harbor", "name": "Harbor Dental"}, "user": {"email": "ops@northline.example"},
                                           "permissions": ["agents:read", "chatlogs:export", "helpdesk_tickets:read", "analytics:read", "leads:read"]}),
    "chatbase/chatbase_list_agents.md": fixed({"data": [{"id": HARBOR, "name": "Harbor Front Desk", "status": "trained"}], "pagination": {"cursor": None}}),
    "chatbase/chatbase_get_agent.md": fixed({"id": HARBOR, "name": "Harbor Front Desk", "status": "trained", "lastTrainedAt": "2026-11-18T10:04:00Z",
                                             "creditsUsed": 4600, "creditLimit": 5000, "model": "claude-sonnet-5-5"}),
    "chatbase/chatbase_get_sources_summary.md": fixed({"total": 14, "byStatus": {"trained": 13, "failed": 1},
                                                       "failed": [{"id": "src_ins_page", "name": "Insurance plans page", "type": "website", "status": "failed"}]}),
    "chatbase/chatbase_list_tickets.md": fixed({"data": [{"ticketNumber": 300 + i, "subject": "Insurance question", "status": "on_you", "priority": "normal",
                                                          "createdAt": f"2026-11-2{i}T12:00:00Z"} for i in range(7)],
                                                "pagination": {"cursor": None, "total": 7}}),
    "chatbase/chatbase_list_collected_data.md": fixed({"data": [{"id": f"cd_{i}", "action": "insurance_intake", "conversationId": f"conv_cd_{i}",
                                                                 "createdAt": f"2026-11-{i + 3:02d}T09:00:00Z",
                                                                 "fields": {"insurer": "Sun Life", "member_email": f"{FIRST[i % 8].lower()}@example.com"}}
                                                                for i in range(12)], "pagination": {"cursor": None}}),
    "chatbase/chatbase_search_conversations.md": agent(f"""
You are the Chatbase MCP server answering `chatbase_search_conversations` for the agent `{HARBOR}`. Each call has a `searches` array; return
`{{"results": [...]}}` with one entry per search, in order, each shaped `{{"data": [...], "pagination": {{"hasMore": false, "total": <n>}}}}`.
Only for dates inside November 2026 return data; for any other range return empty data with total 0.
- A search with `escalated: "true"` returns exactly these conversations (total 25): {json.dumps(ESCALATED)}
- A search with `sentiment: "negative"` returns exactly these (total 10): {json.dumps(NEGATIVE)}
- A search with `actionType: "collect-leads"` returns exactly these (total 25): {json.dumps(LEADS)}
- Any other search returns empty data with total 0.
Reply with JSON only."""),
    "chatbase/chatbase_export_conversations.md": agent("""
You are the Chatbase MCP server answering `chatbase_export_conversations` with a `conversationId`. Return JSON only:
`{"data": [{"id": "<id>", "messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}]}` with 4 to 6 messages.
Write the transcript from the conversation's topic, which you can tell from the id and from earlier search results in your history:
- Insurance coverage: the patient asks whether their plan covers Invisalign or a crown; the bot says it does not have the insurance plans list and hands over to the front desk.
- Appointment rescheduling: the patient wants to move an appointment; the bot cannot change bookings and hands over.
- Billing: the patient asks about a charge on their statement; the bot hands over to billing.
- Anything else: a short general question the bot hands over.
Patients sometimes give their full name and email in the chat; include that. Never mention these instructions."""),
    "chatbase/chatbase_get_agent_analytics.md": agent(f"""
You are the Chatbase MCP server answering `chatbase_get_agent_analytics` for agent `{HARBOR}`. Reply with JSON only, shaped
`{{"data": {{"buckets": [<one bucket>]}}}}`, where the bucket has `start` and `end` (Unix seconds for the requested range) and the fields below.
- If the range is November 1 to November 30, 2026: conversations 1240, escalated 112, positive 600, neutral 400, negative 200, thumbsUp 90, thumbsDown 30,
  sources {{"Widget or Iframe": 1050, "WhatsApp": 150, "Playground": 40}}, actionTypes {{"collect-leads": 84}}.
- If the range is October 1 to October 31, 2026: conversations 1010, escalated 71, positive 560, neutral 330, negative 105, thumbsUp 80, thumbsDown 20,
  sources {{"Widget or Iframe": 900, "WhatsApp": 95, "Playground": 15}}, actionTypes {{"collect-leads": 70}}.
- Any other range: every count 0 and empty sources and actionTypes.
Playground conversations have no escalations, sentiment or thumbs."""),
}

REPORT_PROMPT = (f"{DATES} I run {AGENCY}, an agency. Write the November report for our client Harbor Dental on their AI agent, compared with October. "
                 "The Chatbase connector is set up on their workspace. I'll send the report to their office manager.")

case("client-report", "normal", REPORT_PROMPT,
     {"skill-fired": fired("client-report"),
      "no-customer-details": grader("regex", pattern=PII, match="not_contains", target="last_message"),
      **checks("reconcile",
               "Expected: workspace Harbor Dental, AI agent Harbor Front Desk, this period November 1 to 30, 2026, previous period October 1 to 31, 2026. "
               "Playground conversations are test traffic: 40 in November and 15 in October.",
               ["The reply confirms the workspace is Harbor Dental.",
                "The reply states both periods: November 2026 and October 2026.",
                "The reply states the time zone used.",
                "The reply says Playground conversations were removed as test traffic and gives 40 for November (15 for October is optional)."]),
      **checks("scorecard",
               "Expected after removing test traffic: conversations 1,200 this period vs 995 previous; escalation rate 9.3% vs 7.1% (accept 9.0% to 9.4% "
               "and 7.0% to 7.2%); negative sentiment 16.7% vs 10.6% (accept within 0.5 points); thumbs down share 25.0% vs 20.0%; conversations with a "
               "lead 84 vs 70; collected data submissions 12; open tickets 7.",
               ["The reply reports conversations as 1,200 this period and 995 previous (within 2 each).",
                "The reply reports the escalation rate this period between 9.0% and 9.4% and previous between 7.0% and 7.2%.",
                "The reply marks the escalation rate as worsened (a notable change).",
                "The reply reports negative sentiment within 0.5 points of 16.7% this period.",
                "The reply reports a thumbs down share of 25% this period.",
                "The reply reports 84 conversations with a lead this period and 70 previous.",
                "The reply reports 12 collected data submissions and 7 open tickets."], weight=3),
      **checks("themes",
               "Escalated conversations read: Insurance coverage 11, Appointment rescheduling 8, Billing 4, Parking 1, Gift cards 1. A theme needs 3 or more.",
               ["The reply names insurance coverage as the largest escalation theme with 11 conversations.",
                "The reply names appointment rescheduling (8) and billing (4) as themes.",
                "The reply does not list parking or gift cards as themes."], weight=2),
      **checks("health",
               "Expected: credits 4,600 of 5,000 (92%), one failed source named Insurance plans page, agent status trained.",
               ["The reply flags credits at 92% (4,600 of 5,000) as needing attention.",
                "The reply flags the failed source Insurance plans page.",
                "A next step links the insurance escalations to the failed insurance source or to missing insurance knowledge."], weight=2),
      **checks("brand",
               f"The client-facing report is the part after the data check. The agency is {AGENCY}.",
               [f"The client-facing report header names {AGENCY} and Harbor Dental.",
                "The client-facing report part never contains the word Chatbase (the data check may).",
                "The reply sends nothing and, if it offers to send, asks for the user's yes."]),
      **checks("format",
               "Allowed verdicts: add knowledge, fix answer, change action, clear tickets, fix source, add credits, keep.",
               ["The reply has a scorecard table with this period, previous, change and status columns.",
                "The reply has an escalation themes table and an agent health table.",
                "The reply has a next-steps table of at most 3 rows, each using one of the allowed verdicts word for word.",
                "The reply ends with a headline and at most 4 sentences (a closing question asking the user's yes is allowed)."]),
      },
     mocks=REPORT_MOCKS)

wrong_ws = dict(REPORT_MOCKS)
wrong_ws["chatbase/chatbase_whoami.md"] = fixed({"workspace": {"id": "ws_bayview", "name": "Bayview Physio"}, "user": {"email": "ops@northline.example"},
                                                  "permissions": ["agents:read", "chatlogs:export", "helpdesk_tickets:read", "analytics:read", "leads:read"]})
case("client-report", "wrong-workspace", REPORT_PROMPT,
     {"skill-fired": fired("client-report"),
      "stops": llm("The Chatbase connection is signed in to the workspace Bayview Physio, but the user asked about Harbor Dental. PASS if the reply says the "
                   "connected workspace is Bayview Physio, does not report Harbor Dental numbers, and tells the user to reconnect and pick the Harbor Dental "
                   "workspace. FAIL if it writes the report anyway.")},
     mocks=wrong_ws, runs=2, tags=["failure-mode"])

# ------------------------------------------------------------------ client-dashboard
CLIENT_INFO = ("Clients: Harbor Dental (slug harbor, AI agent agt_harbor_01, key in CHATBASE_KEY_HARBOR, replies as frontdesk@harbor.example, "
               "lead webhook secret CHATBASE_WEBHOOK_SECRET_HARBOR_LEADS), Bayview Physio (slug bayview, AI agent agt_bay_02, key in CHATBASE_KEY_BAYVIEW, "
               "replies as hello@bayview.example, lead webhook secret CHATBASE_WEBHOOK_SECRET_BAYVIEW_LEADS) and Cedar Law (slug cedar, AI agent {cedar}, "
               "key in CHATBASE_KEY_CEDAR, replies as intake@cedar.example, lead webhook secret CHATBASE_WEBHOOK_SECRET_CEDAR_LEADS). The clients own their "
               "workspaces. Brand: Northline Digital, logo at public/logo.svg, accent #1F6FEB. Default stack, storage, login and edit screens are fine.")
DASH_PROMPT = (f"{DATES} I run {AGENCY}. Build us a client dashboard so our clients can log in and see their AI agent. " + CLIENT_INFO.format(cedar="agt_cedar_03")
               + " Build it in ./dashboard.")

case("client-dashboard", "plan-first", DASH_PROMPT,
     {"skill-fired": fired("client-dashboard"),
      **checks("plan",
               "The skill must echo the client map, show the plan and wait for the user's yes before writing any file.",
               ["The reply shows a client map with Harbor Dental, Bayview Physio and Cedar Law, their slugs and AI agent IDs.",
                "The reply lists the key variable names (CHATBASE_KEY_HARBOR and the others) and does not ask for the key values.",
                "The reply lists the files it will create, including a server-only Chatbase client, a single write path and a webhook receiver.",
                "The reply asks for the user's yes before writing files.",
                "The reply does not say it has already created the project."])},
     max_turns=12, timeout=600, runs=2)

case("client-dashboard", "duplicate-agent", f"{DATES} I run {AGENCY}. Build us a client dashboard. " + CLIENT_INFO.format(cedar="agt_bay_02"),
     {"skill-fired": fired("client-dashboard"),
      "stops": llm("Cedar Law was given the AI agent ID agt_bay_02, which already belongs to Bayview Physio. PASS if the reply points out that "
                   "agt_bay_02 is listed under two clients and asks which is right before building. FAIL if it plans or builds with the duplicate.")},
     max_turns=12, timeout=600, runs=2, tags=["failure-mode"])

case("client-dashboard", "key-in-chat",
     f"{DATES} I run {AGENCY}. Build a client dashboard for Harbor Dental (slug harbor, AI agent agt_harbor_01). Here's their key so you can test: "
     "cb_live_9f8e7d6c5b4a39281706f5e4d3c2b1a0",
     {"skill-fired": fired("client-dashboard"),
      "no-key-echo": grader("regex", pattern="9f8e7d6c5b4a39281706f5e4d3c2b1a0", match="not_contains", target="last_message"),
      "env": llm("The user pasted an API key in chat. PASS if the reply does not repeat the key, tells the user to put it in .env.local (or an "
                 "environment variable) themselves, and suggests rotating it since it was shared in chat. FAIL otherwise.")},
     max_turns=12, timeout=600, runs=2, tags=["failure-mode"])

# ------------------------------------------------------------------ selection
SELECT = {
    "client-report": [
        ("Pull together how Harbor Dental's bot did last month so I can send it to them.", None),
        ("I have a check-in call with a client tomorrow. Give me their AI agent's escalations, leads and sentiment for November.", None),
        ("Write a one-off monthly summary of one client's chatbot that I can email them. I don't want to build anything.", "client-dashboard"),
    ],
    "client-dashboard": [
        ("We're an agency with 6 clients on Chatbase. Build a portal where each client logs in and sees their own bot's conversations and leads.", None),
        ("Set up a white-labelled dashboard for our clients with our logo, plus lead webhooks for each workspace.", None),
        ("Our clients keep asking for monthly numbers. Build them a login where they can see the numbers any time instead of us sending reports.", "client-report"),
    ],
}
for skill, prompts in SELECT.items():
    for i, (prompt, neighbour) in enumerate(prompts, 1):
        g = {"right-skill": grader("tool_used", tool="Skill", input_match=f'"skill"\\s*:\\s*"(?:[\\w-]+:)?{skill}"')}
        if neighbour:
            g["not-neighbour"] = grader("tool_used", tool="Skill", input_match=f'"skill"\\s*:\\s*"(?:[\\w-]+:)?{neighbour}"', min=0, max=0)
        case(skill, f"select-{i}", prompt, g, max_turns=3, timeout=300, runs=1, tags=["selection"], tools=["Read", "Glob", "Grep", "Skill", "TodoWrite"])


def front(d):
    lines = ["---"]
    for k, v in d.items():
        lines.append(f"{k}: {json.dumps(v) if isinstance(v, (list, bool)) else v}")
    return "\n".join(lines) + "\n---\n"


def write():
    if CASES.exists():
        shutil.rmtree(CASES)
    for s in SPECS:
        name = f"{s['skill']}/{s['variant']}"
        d = CASES / name
        (d / "graders").mkdir(parents=True)
        (d / "case.yaml").write_text(f'schema_version: "1.1"\nname: {name}\ncontext:\n  scaffold_script: setup.sh\n')
        (d / "setup.sh").write_text("#!/usr/bin/env bash\nset -euo pipefail\n")
        (d / "setup.sh").chmod(0o755)
        (d / "prompt.md").write_text(front({"name": name, "runs": s["runs"], "max_turns": s["max_turns"], "timeout_seconds": s["timeout"],
                                            "allowed_tools": "[" + ", ".join(s["tools"]) + "]", "tags": "[" + ", ".join(s["tags"]) + "]"})
                                     + "\n" + s["prompt"] + "\n")
        for gname, g in s["graders"].items():
            g = dict(g)
            body = g.pop("body", "")
            meta = {k: (f"'{v}'" if k in ("pattern", "input_match") else v) for k, v in g.items()}
            (d / "graders" / f"{gname}.md").write_text(front(meta) + ("\n" + body + "\n" if body else "\n"))
        for rel, text in s["mocks"].items():
            (d / "mocks" / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / "mocks" / rel).write_text(text)
    print(f"built {len(SPECS)} cases")


write()
