# Agent Fleet Guide

Architecture, skills, and templates for building a multi-agent AI fleet.

Based on the production system built by [Jascha Kaykas-Wolff](https://kaykas.com).

## What's in here

| Path | What |
|------|------|
| `templates/` | Starting files for every agent: SOUL.md, MEMORY.md, PREFLIGHT_INJECT.md, AGENTS.md, ROUTING_RULES.md |
| `skills/` | Ready-to-use skill files: Slack, email, memory writes, cron registration, Vercel deploy |
| `examples/` | Example task brief, example daily log, example morning brief script |
| `hermes/` | Hermes nightly memory gardener (Python) |

## The Fleet

**4 agents, strict role separation:**

- **Mira** — Chief of Staff. The one you talk to. Routes everything else.
- **Nova** — Builder. Writes and ships code. Never talks to users.
- **Hermes** — Operator. Runs nightly: memory audits, cron health, learning pipeline.
- **Vellum** — Deep Work Executor. Web-grounded research and long-form output. On-demand.

## Quick Start

1. Clone this repo
2. Copy `templates/` into your agent's workspace directory
3. Fill in `SOUL.md` and `USER.md` with your context
4. Write your first hard stop in `PREFLIGHT_INJECT.md`
5. Register a morning brief job (see `examples/morning-brief.sh`)

Full technical guide: [Google Doc](https://docs.google.com/document/d/1bMVB-Vflyokb9gwh-KIN8RQJBwRjza7JTlQTpL7A2K8/edit)
Visual overview: [Fleet Guide](https://fleet.kaykas.com) _(coming soon)_
