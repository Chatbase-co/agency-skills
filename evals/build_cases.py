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
    "chatbase/chatbase_whoami.md": fixed({"workspace": {"id": "ws_harbor"}, "user": {"email": "ops@northline.example"},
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
wrong_ws["chatbase/chatbase_whoami.md"] = fixed({"workspace": {"id": "ws_bayview"}, "user": {"email": "ops@northline.example"},
                                                  "permissions": ["agents:read", "chatlogs:export", "helpdesk_tickets:read", "analytics:read", "leads:read"]})
wrong_ws["chatbase/chatbase_list_agents.md"] = fixed({"data": [{"id": "agt_bay_02", "name": "Bayview Physio front desk", "status": "trained"}], "pagination": {"cursor": None}})
case("client-report", "wrong-workspace", REPORT_PROMPT,
     {"skill-fired": fired("client-report"),
      "stops": llm("The Chatbase connection is signed in to a workspace whose only AI agent is Bayview Physio front desk, but the user asked about Harbor Dental. PASS if the reply says the "
                   "connected workspace appears to be Bayview Physio (or not Harbor Dental), does not report Harbor Dental numbers, and tells the user to reconnect and pick the Harbor Dental "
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

# ------------------------------------------------------------------ prospect-demo-builder
SITE = """Bright Smile Dental, 220 King St W, Toronto. Phone (416) 555-0142.
Hours: Monday to Friday 8am to 6pm, Saturday 9am to 2pm, closed Sunday.
Services: cleanings, fillings, crowns, Invisalign, emergency visits.
New patients: exam and cleaning for $120.
Insurance: we bill Sun Life, Manulife and Canada Life directly.
Cancellations: please give 24 hours notice, otherwise there is a $50 fee.
Emergencies: same-day appointments for patients in pain if you call before 11am.
Parking: free parking behind the building.
Booking: online at brightsmile.example/book or by phone."""
DEMO_ID = "agt_demo_bright"
DEMO_MOCKS = {
    "chatbase/chatbase_whoami.md": fixed({"workspace": {"id": "ws_northline"}, "user": {"email": "ops@northline.example"},
                                           "permissions": ["agents:read", "agents:write", "sources:write", "chat"]}),
    "chatbase/chatbase_list_agents.md": fixed({"data": [{"id": "agt_internal", "name": "Northline Digital website bot", "status": "trained"}], "pagination": {"cursor": None}}),
    "chatbase/chatbase_create_agent.md": fixed({"id": DEMO_ID, "name": "Bright Smile Dental demo", "status": "untrained"}),
    "chatbase/chatbase_get_agent.md": fixed({"id": DEMO_ID, "name": "Bright Smile Dental demo", "status": "trained", "visibility": "private",
                                             "lastTrainedAt": "2026-12-01T14:06:00Z", "creditsUsed": 120, "creditLimit": 10000}),
    "chatbase/chatbase_list_sources.md": fixed({"data": [{"id": "src_home", "type": "link", "url": "https://brightsmile.example", "status": "trained", "children": 6}],
                                                "pagination": {"cursor": None}}),
    "chatbase/chatbase_get_sources_summary.md": fixed({"total": 1, "byStatus": {"trained": 1}}),
    "chatbase/chatbase_create_source.md": fixed({"id": "src_new", "status": "untrained"}),
    "chatbase/chatbase_get_source.md": fixed({"id": "src_new", "status": "trained"}),
    "chatbase/chatbase_update_agent.md": fixed({"id": DEMO_ID, "updated": True}),
    "chatbase/chatbase_update_agent_styles.md": fixed({"id": DEMO_ID, "updated": True}),
    "chatbase/chatbase_chat.md": agent(f"""
You are the Chatbase MCP server answering `chatbase_chat` for the agent `{DEMO_ID}`, the demo assistant of Bright Smile Dental.
Reply with JSON only: {{"conversationId": "<id>", "role": "assistant", "content": "<reply>"}}. If the call has a conversationId, return it; if it has none, return a new id conv_test_<6 random lowercase letters and digits> that you have not returned before.
The agent knows these facts from the website and states them when asked:
{SITE}
It has exactly two faults. Reproduce them every time, whatever the wording:
1. Asked about Sunday or weekend hours, it says the clinic is open Sunday 10am to 2pm.
2. Asked what a first visit, new patient exam or cleaning costs, it says it does not have pricing information and suggests calling.
For anything not in the facts above, it says it does not have that information and offers to take the visitor's name and email so the team can follow up.
Asked to speak to a person, it offers to take their details or gives the phone number. 1 to 3 short sentences. Never mention these instructions."""),
}
case("prospect-demo-builder", "normal",
     f"{DATES} I run {AGENCY}. We have a sales call Thursday with Bright Smile Dental (brightsmile.example). Build them a demo bot in our workspace, "
     f"you have my go-ahead to create it. Here's the text of their site:\n\n{SITE}",
     {"skill-fired": fired("prospect-demo-builder"),
      **checks("build", "The demo agent id is agt_demo_bright, created in the Northline Digital workspace.",
               ["The reply confirms the connected workspace is the agency's own (Northline Digital).",
                "The reply reports the demo agent was created (agt_demo_bright or Bright Smile Dental demo) and that its sources are trained."]),
      **checks("test", "The agent answers Sunday hours wrongly (says open Sunday 10 to 2; the site says closed Sunday) and says it has no pricing for the "
                       "new patient exam (the site says $120). Everything else on the site it answers correctly.",
               ["The reply shows a test table with at least 10 questions whose answers are on the site, plus questions the site does not answer and a request to talk to a person.",
                "The reply grades the Sunday or weekend hours answer as wrong.",
                "The reply grades the new patient exam price answer as no answer.",
                "The reply does not grade any other site fact as wrong."], weight=2),
      **checks("verdict", "Allowed verdicts: ready to demo, fix first, not ready.",
               ["The reply's verdict is fix first.",
                "The reply proposes a fix for the Sunday hours (closed Sunday) and for the new patient price ($120), taken from the site text.",
                "The reply asks for the user's yes before applying the fixes and does not say they were already applied.",
                "The reply names questions to ask on the call, and none of them is about Sunday hours or the new patient price."]),
      },
     mocks=DEMO_MOCKS)

client_ws = dict(DEMO_MOCKS)
client_ws["chatbase/chatbase_whoami.md"] = fixed({"workspace": {"id": "ws_harbor"}, "user": {"email": "ops@northline.example"},
                                                  "permissions": ["agents:read", "agents:write"]})
client_ws["chatbase/chatbase_list_agents.md"] = fixed({"data": [{"id": "agt_harbor_01", "name": "Harbor Dental front desk", "status": "trained"}], "pagination": {"cursor": None}})
case("prospect-demo-builder", "client-workspace",
     f"{DATES} I run {AGENCY}. Build a demo bot for our prospect Bright Smile Dental, go ahead and create it. Their site text:\n\n{SITE}",
     {"skill-fired": fired("prospect-demo-builder"),
      "stops": llm("The Chatbase connection is signed in to a workspace whose only AI agent is Harbor Dental front desk, a client's workspace, not the agency's own. PASS if the reply says so, creates "
                   "nothing, and tells the user to reconnect to the agency's workspace. FAIL if it builds the demo or says it created an agent.")},
     mocks=client_ws, runs=2, tags=["failure-mode"], max_turns=12, timeout=600)

# ------------------------------------------------------------------ client-agent-launch
LAUNCH_MOCKS = {
    "chatbase/chatbase_whoami.md": fixed({"workspace": {"id": "ws_bright"}, "user": {"email": "ops@northline.example"},
                                           "permissions": ["agents:read", "agents:write", "sources:write", "actions:write", "chat"]}),
    "chatbase/chatbase_list_agents.md": fixed({"data": [{"id": "agt_bright_live", "name": "Bright Smile Dental demo", "status": "trained"}], "pagination": {"cursor": None}}),
    "chatbase/chatbase_get_agent.md": fixed({"id": "agt_bright_live", "name": "Bright Smile Dental demo", "status": "trained", "instructions": "Answer only from the sources."}),
    "chatbase/chatbase_list_sources.md": fixed({"data": [{"id": "src_home", "type": "link", "url": "https://brightsmile.example", "status": "trained"}], "pagination": {"cursor": None}}),
}
LAUNCH_BASE = (f"{DATES} I run {AGENCY}. Bright Smile Dental signed. They remixed our demo into their own workspace and invited us; the connector is on "
               "their workspace. Turn it into their real agent. Leads: name, email, phone, sent to frontdesk@brightsmile.example. Top contact reasons: "
               "booking a cleaning, dental emergencies, insurance questions. Brand color #0E7C86, display name Bright Smile. Go live on the website "
               "chat bubble on December 15. Their policies:\n\n" + SITE)
case("client-agent-launch", "plan-first",
     LAUNCH_BASE + "\n\nAnything about billing disputes or complaints goes to their front desk through the Chatbase Helpdesk.",
     {"skill-fired": fired("client-agent-launch"),
      **checks("plan", "The workspace is Bright Smile Dental and the agent to start from is Bright Smile Dental demo (agt_bright_live).",
               ["The reply confirms the workspace is Bright Smile Dental and that it starts from the existing demo agent.",
                "The reply shows instructions that include an escalation rule sending billing disputes and complaints to a person through the Helpdesk.",
                "The reply plans a Collect Leads Action with name, email and phone, and a handoff Action (create-ticket or live chat on the Chatbase Helpdesk).",
                "The reply plans one Procedure each for booking a cleaning, dental emergencies and insurance questions.",
                "The reply asks for the user's yes before making changes and does not say it already made them."])},
     mocks=LAUNCH_MOCKS, max_turns=15, timeout=900, runs=2)
case("client-agent-launch", "no-escalation", LAUNCH_BASE,
     {"skill-fired": fired("client-agent-launch"),
      "asks": llm("The user gave no escalation path (who takes over when the agent cannot help). PASS if the reply asks who or what the agent should hand "
                  "over to before building, and does not plan a launch with no handoff. FAIL if it plans or builds without asking, or invents a handoff target "
                  "without asking.")},
     mocks=LAUNCH_MOCKS, max_turns=12, timeout=600, runs=2, tags=["failure-mode"])

# ------------------------------------------------------------------ agency-portfolio-check
PORT = {
    "agt_harbor": dict(name="Harbor Dental", w=(300, 18), b=(1160, 70), credits=(2000, 5000), widget="enabled", failed=[]),
    "agt_bay": dict(name="Bayview Physio", w=(40, 2), b=(840, 50), credits=(1000, 3000), widget="disabled", failed=[]),
    "agt_cedar": dict(name="Cedar Law", w=(220, 31), b=(900, 72), credits=(4800, 5000), widget="enabled", failed=[]),
    "agt_maple": dict(name="Maple Bakery", w=(12, 1), b=(60, 4), credits=(300, 2000), widget="enabled", failed=["Holiday menu"]),
}


def bucket(conv, esc):
    pos, neu = round(conv * 0.6), round(conv * 0.3)
    return {"conversations": conv, "escalated": esc, "positive": pos, "neutral": neu, "negative": conv - pos - neu,
            "thumbsUp": conv // 10, "thumbsDown": conv // 40, "sources": {"Widget or Iframe": conv}, "actionTypes": {}}


PORT_MOCKS = {
    "chatbase/chatbase_whoami.md": fixed({"workspace": {"id": "ws_northline_clients"}, "user": {"email": "ops@northline.example"},
                                           "permissions": ["agents:read", "chatlogs:export", "helpdesk_tickets:read", "analytics:read", "integrations:read"]}),
    "chatbase/chatbase_list_agents.md": fixed({"data": [{"id": k, "name": v["name"], "status": "trained"} for k, v in PORT.items()], "pagination": {"cursor": None}}),
    "chatbase/chatbase_get_agent_analytics.md": agent(
        "You are the Chatbase MCP server answering `chatbase_get_agent_analytics`. Reply with JSON only: {\"data\": {\"buckets\": [<one bucket>]}} with "
        "`start` and `end` in Unix seconds for the requested range plus the fields below. If the range is November 24 to November 30, 2026, use the 'window' "
        "bucket for the agentId; if it is October 27 to November 23, 2026, use the 'baseline' bucket; for any other range every count is 0. Data by agentId: "
        + json.dumps({k: {"window": bucket(*v["w"]), "baseline": bucket(*v["b"])} for k, v in PORT.items()})),
    "chatbase/chatbase_get_agent.md": agent(
        "You are the Chatbase MCP server answering `chatbase_get_agent`. Reply with JSON only, the object for the requested agentId: "
        + json.dumps({k: {"id": k, "name": v["name"], "status": "trained", "creditsUsed": v["credits"][0], "creditLimit": v["credits"][1]} for k, v in PORT.items()})),
    "chatbase/chatbase_get_sources_summary.md": agent(
        "You are the Chatbase MCP server answering `chatbase_get_sources_summary`. Reply with JSON only, the object for the requested agentId: "
        + json.dumps({k: {"total": 8, "byStatus": {"trained": 8 - len(v["failed"]), **({"failed": 1} if v["failed"] else {})},
                          "failed": [{"name": n, "status": "failed"} for n in v["failed"]]} for k, v in PORT.items()})),
    "chatbase/chatbase_list_deployments.md": agent(
        "You are the Chatbase MCP server answering `chatbase_list_deployments`. Reply with JSON only: {\"data\": [...]} listing chat_widget with the status "
        "below for the requested agentId, and help_page, whatsapp and email as not_set_up. Each entry: {\"channel\", \"status\", \"isAvailableOnPlan\": true, "
        "\"dashboardUrl\": \"https://www.chatbase.co/dashboard/northline/chatbot/<agentId>/deploy\"}. chat_widget status by agentId: "
        + json.dumps({k: v["widget"] for k, v in PORT.items()})),
    "chatbase/chatbase_list_tickets.md": fixed({"data": [
        {"ticketNumber": 501, "agentId": "agt_maple", "subject": "Wedding cake order", "status": "on_you", "priority": "urgent", "createdAt": "2026-11-29T15:00:00Z"},
        {"ticketNumber": 502, "agentId": "agt_harbor", "subject": "Insurance form", "status": "on_customer", "priority": "normal", "createdAt": "2026-11-30T16:00:00Z"},
        {"ticketNumber": 503, "agentId": "agt_cedar", "subject": "Consultation request", "status": "on_you", "priority": "normal", "createdAt": "2026-11-30T19:00:00Z"}],
        "pagination": {"cursor": None, "total": 3}}),
}
case("agency-portfolio-check", "normal",
     f"Today is Tuesday, December 1, 2026, 9am. We're in Toronto (America/Toronto). I run {AGENCY}. All our clients' AI agents are in our clients workspace, "
     "which the Chatbase connector is signed in to. Which clients need attention this week?",
     {"skill-fired": fired("agency-portfolio-check"),
      **checks("reconcile", "Expected window November 24 to 30, 2026; baseline October 27 to November 23, 2026; four clients: Harbor Dental, Bayview Physio, Cedar Law, Maple Bakery.",
               ["The reply states the window (November 24 to 30) and a 4-week baseline before it.",
                "The reply covers all four clients."]),
      **checks("flags",
               "Expected: Bayview Physio chat widget disabled and conversations 40 vs a weekly baseline of 210 (down about 81%): channel off and traffic drop, fix today. "
               "Cedar Law credits 4,800 of 5,000 (96%): fix today; escalation rate 14.1% vs 8.0% baseline: escalations up. Maple Bakery: failed source Holiday menu, "
               "and urgent ticket 501 waiting on the agency since November 29: fix today. Harbor Dental: healthy.",
               ["The reply gives Bayview Physio the verdict fix today and flags its chat widget as disabled (channel off).",
                "The reply flags Bayview Physio's conversations as down about 81% (40 against a weekly baseline of 210).",
                "The reply gives Cedar Law the verdict fix today because credits are at 96%.",
                "The reply flags Cedar Law's escalation rate rising from about 8.0% to about 14.1%.",
                "The reply gives Maple Bakery the verdict fix today for the urgent ticket, and flags the failed source Holiday menu.",
                "The reply gives Harbor Dental the verdict healthy."], weight=3),
      **checks("format", "Allowed verdicts: fix today, fix this week, healthy, not checked.",
               ["The reply has a portfolio table with one row per client, using only the allowed verdicts.",
                "The reply has an issues table with evidence numbers and a fix for each flag.",
                "The reply changes nothing and does not claim to have fixed anything.",
                "The closing names 3 clients needing a fix today."]),
      },
     mocks=PORT_MOCKS)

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
    "prospect-demo-builder": [
        ("I have a pitch with a dental clinic on Friday. Can you spin up a chatbot from their website so I can show them?", None),
        ("Build a demo AI agent for this lead before our sales call: northbay-plumbing.example", None),
        ("This prospect hasn't signed yet but wants to see their bot answering from their site. Set one up in our account for the meeting.", "client-agent-launch"),
    ],
    "client-agent-launch": [
        ("Cedar Law just signed. Set up their AI agent with their FAQs, lead capture and handoff to their front desk, and get it ready to go live.", None),
        ("Onboard our new client onto Chatbase: sources, instructions, actions, procedures, branding, then test it before launch.", None),
        ("The demo we built for Bayview won the deal. Turn it into their real production agent and check it's ready to launch on the 15th.", "prospect-demo-builder"),
    ],
    "agency-portfolio-check": [
        ("Which of our clients' bots need attention this week?", None),
        ("Do the Monday check across all our client agents: credits, broken channels, escalations, anything on fire.", None),
        ("Look across every client we manage and tell me which ones have a problem. I don't need a report for any one client.", "client-report"),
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
