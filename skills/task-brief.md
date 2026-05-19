---
name: task-brief
description: How to write a task brief for the builder agent
metadata:
  type: procedure
---

# Task Brief

Use this format when delegating any build task to the builder agent.

## Template

```markdown
## Task Brief — [YYYY-MM-DD]
**Type:** feature | fix | script | deploy | refactor
**Project:** [repo name or absolute path]
**Goal:** [one sentence — what does done look like]

**Context:**
[What the builder needs to know that isn't obvious from the repo.
Current state, recent changes, why this is being done now.]

**Constraints:**
- [Thing it must not break]
- [Thing it must not change]
- [Performance or size requirement if relevant]

**Output:**
[What to produce: PR link / deployed URL / file path / test results]

**Verify by:**
[Specific check that confirms it worked — URL, command output, screenshot]
```

## Rules
- Goal must be one sentence. If you can't write it in one sentence, the task isn't scoped.
- Constraints are required. "Don't break anything" is not a constraint.
- Verify step is required. If you can't say how to verify it, you don't know what done looks like.

## Never do
- Send a vague task ("fix the login page")
- Skip the constraints section
- Skip the verify step
