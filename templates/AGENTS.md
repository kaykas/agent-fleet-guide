# AGENTS.md — Fleet Map

## Privacy Boundaries (CRITICAL — READ FIRST)
[Define which agents can access which data. Be explicit.]

- **[Main agent]** = full access to owner data
- **[Specialist agents]** = access only to their domain
- **[Watchdog agent]** = health signals only, no content access

## Agent Roster

| Agent | Role | Runs On | Activated By |
|-------|------|---------|-------------|
| [Name] | Chief of Staff | [server] | Owner directly |
| [Name] | Builder | [server] | Main agent brief |
| [Name] | Operator | [server] | Schedule (nightly) |
| [Name] | Deep Work | [laptop] | Main agent or owner |

## Routing Rules
- Inbound request → Main agent decides
- Needs code written → Brief to Builder
- Needs web research + long-form output → Activate Deep Work agent
- Scheduled maintenance → Operator handles

## Hard Routing Rules
[List specific message types and where they route]
