---
name: display-tasks
description: "Use when rendering a canonical task packet JSON object as a concise user-facing Markdown summary table."
selection:
  role: owner
  tags:
    actions: [render]
    inputs: [canonical task JSON]
    outputs: [Markdown summary table]
    topics: [task summaries]
  use_when: [an approved task packet needs a concise user-facing summary table]
  not_for: [modifying task JSON or executing tasks]
class: inline
---

# Display Tasks

Reloadable checklist for rendering an approved canonical task packet (`~/.config/opencode/schemas/task-packet.schema.json`) as a concise user-facing Markdown summary table.

## Table Format

```markdown
| Task | Purpose | Depends on | Starting files | Suggested outputs | Skills |
| ---- | ------- | ---------- | -------------- | ----------------- | ------ |
```

## Column Rules

- **Task:** `tasks[*].taskId`.
- **Purpose:** `tasks[*].purpose` (truncate cleanly around 80 characters if longer).
- **Depends on:** comma-separated `tasks[*].dependencies[*].taskId`, or `none` when empty.
- **Starting files:** compact comma-separated basenames from `tasks[*].filesToRead` (stripping a shared directory prefix), or `none` when empty.
- **Suggested outputs:** compact comma-separated basenames from `tasks[*].filesToWrite` the same way, or `none` when empty.
- **Skills:** comma-separated `tasks[*].skills`, or `none` when empty.

## Execution Steps

1. Confirm you have the accepted canonical task-packet root (`summary`, `slug`, `planningContext`, non-empty `tasks`).
2. Format one row per task using the column rules above.
3. Present the Markdown table cleanly to the user (at most a brief one-line lead-in if helpful).

## Guardrails

- Never expose `context`, `contracts`, `executionInstructions`, `verification`, `expectedOutput`, or raw packet JSON to the user.
- Never pass the rendered summary table to a `worker` subagent.
- Do not modify or execute packet contents here.
