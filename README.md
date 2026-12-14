# Agency Skills: skills for agencies that build AI agents for their clients

Skills for Claude Code, Codex and any tool that speaks MCP, for agencies and freelancers who build and run Chatbase AI agents for their clients. Connect the Chatbase MCP and your assistant reads each client's AI agent live: conversations, escalations, leads, tickets and agent health. These skills turn that into finished client work under your agency's brand.

**[Connect Chatbase in one click →](https://www.chatbase.com/mcp?utm_source=github&utm_content=agency-skills)**

Each skill is a plain Markdown file with written rules, so it runs the same way for every client and you can change a threshold by editing a number. Anything a client will see carries your agency's name, never ours. Skills that only report change nothing. Skills that build or change something show you the full plan first and wait for your yes.

## Get started

**1. Connect the Chatbase MCP** to the tool you use, signed in with the account that has access to your clients' workspaces. One connection reads one workspace; reconnect to switch clients.

| Tool | How to connect |
|------|----------------|
| Claude (claude.ai or Desktop) | Settings → Connectors → Add custom connector → paste `https://mcp.chatbase.co/api/mcp` |
| Claude Code | `claude mcp add --transport http chatbase https://mcp.chatbase.co/api/mcp` |
| ChatGPT and Codex | Add the Chatbase plugin: [steps on chatbase.com/mcp](https://www.chatbase.com/mcp?utm_source=github&utm_content=agency-skills) |
| Anything else that speaks MCP | Add the server `https://mcp.chatbase.co/api/mcp` |

**2. Add the skills.**

- **Claude Code:** install the plugin (the Chatbase connector comes with it):

  ```
  claude plugin marketplace add Chatbase-co/agency-skills
  claude plugin install agency-skills@chatbase-agency
  ```

- **Claude (claude.ai or Desktop):** zip a skill's folder and upload it in the Skills section of your settings.
- **ChatGPT:** zip a skill's folder, then go to Plugins → Skills → Add → Upload from your computer.
- **Codex:** copy the skill folders into `~/.agents/skills/` (or `.agents/skills/` in a repo).
- **Any other tool:** each skill is one Markdown file (`skills/<name>/SKILL.md`). Add it wherever your tool takes skills or instructions.

Download everything: [all-agency-skills.zip](all-agency-skills.zip).

**3. Ask:** "build a demo bot for this prospect", "get our new client live by the 15th", "which clients need attention this week", "write Harbor Dental's November report", "build a dashboard our clients can log in to".

---

## The skills

| Area | Skill | What it does |
|------|-------|--------------|
| Winning clients | prospect-demo-builder | Builds a demo AI agent from a prospect's website in your workspace, with their logo and color, tests it with questions from their site, and tells you which questions are safe to ask on the sales call. |
| Launching client agents | client-agent-launch | Takes a signed client to a live agent: sources, instructions with escalation rules, lead capture and handoff, Procedures for their top contact reasons, branding, a 20-question launch test with a pass bar, and a go-live checklist. |
| Running client accounts | client-report | A monthly report on one client's AI agent: conversations, escalations, sentiment, leads and agent health against the previous period, where escalations came from, and up to three fixes. Read-only. |
| Running client accounts | agency-portfolio-check | A weekly check across every client's AI agent: credits running out, channels switched off, traffic drops, rising escalations, failed sources and urgent tickets left waiting, each against that client's own last four weeks. Read-only. |
| Client dashboards | client-dashboard | Builds a white-label dashboard your clients log in to: their conversations, leads, tickets and analytics, plus the changes they can make themselves (instructions, Data Sources, Actions, Chat Bubble), with role checks, an audit log and lead webhooks. |

Each skill is in `skills/<name>/SKILL.md`. The same files, numbered and grouped by area, are in the `Agency skills for …` folders. The rules every skill follows are in [SKILL-STANDARD.md](SKILL-STANDARD.md).

For an in-house support team's own work (AI resolution audits, help center gaps, QA, triage), use [cx-engineering-skills](https://github.com/Chatbase-co/cx-engineering-skills). Both repos install side by side; each skill names its nearest neighbour so they don't compete.

---

## Common questions

**Who are these for?** Agencies and freelancers in the [Chatbase Experts program](https://www.chatbase.co/docs/user-guides/chatbase-experts/experts-program) and anyone else who builds AI agents for clients.

**Will my clients see the Chatbase name?** No. Reports and dashboards use your agency's name and say "your AI agent".

**Does it work across many clients?** Yes, one client at a time. Each run checks it is connected to the right client's workspace first, and never puts two clients' numbers in one table.

**Will a skill change a client's AI agent?** client-report and agency-portfolio-check never do. prospect-demo-builder builds only in your own workspace. client-agent-launch shows every change in full and waits for your yes, and never switches a channel on. client-dashboard builds code in a folder you approve and tests writes against a local fake API, never a client's real workspace.

**Can I change a threshold?** Yes, edit the number in the SKILL.md.

**Are they free?** Yes, MIT licensed.

## Evals

`evals/build_cases.py` writes the cases in `evals/cases/`: a full run of each skill against mocked Chatbase data with known answers, failure modes (wrong workspace connected, an AI agent listed under two clients, an API key pasted in chat), and skill-selection prompts. Run them with `claude plugin eval evals/cases --json > results.json` and summarize with `python3 evals/summarize.py results.json`.

## Support

Questions: **support@chatbase.co**

---

Built by [Chatbase](https://www.chatbase.com?utm_source=github&utm_content=agency-skills): AI agents for customer service.
