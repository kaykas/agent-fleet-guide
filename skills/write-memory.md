---
name: write-memory
description: When and how to update memory files correctly
metadata:
  type: procedure
---

# Write Memory

## When to update MEMORY.md
- A project status changes materially
- A key decision is made
- A person's contact info or role changes
- A critical rule is added or modified
- Current state diverges from what MEMORY.md says

## When NOT to update MEMORY.md
- Routine task completion (log to daily file instead)
- Temporary context (log to daily file instead)
- Anything that will be irrelevant in 2 weeks

## How to update MEMORY.md
1. Read the current file first
2. Check character count — must stay under 8,000 chars
3. If adding content would exceed budget: distill an existing section first
4. Make the targeted edit
5. Do not rewrite sections that don't need changing

## Daily log format
File: `memory/YYYY-MM-DD.md`
```
## HH:MM — [Topic]
[What happened. What changed. What was decided. Links to artifacts.]
```
Write during the session, not at the end. If you wait, you forget.

## Never do
- Append indefinitely to MEMORY.md without distilling
- Write the same fact to both MEMORY.md and a daily log
- Leave MEMORY.md with stale state (e.g. "in progress" task that shipped 3 days ago)
