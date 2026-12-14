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
  use_when: [canonical task packet JSON needs a safe user-facing summary]
  not_for: [changing task JSON or executing tasks]
class: inline
---

# Display Tasks

Render a canonical task packet (`~/.config/opencode/schemas/task-packet.schema.json`) into a concise Markdown table showing only safe user-facing columns.

## Input

Accept exactly one canonical task-packet JSON object containing `summary`, `slug`, `planningContext`, and a non-empty `tasks` array where each task has `taskId`, `purpose`, `context`, `contracts`, `filesToRead`, `filesToWrite`, `skills`, `executionInstructions`, `verification`, `expectedOutput`, and `dependencies`. Reject plaintext packets, bare arrays, single task objects, and non-canonical shapes.

## Output

A single Markdown table with no surrounding commentary:

```markdown
| Purpose | Starting files | Suggested outputs | Skills |
| ------- | -------------- | ----------------- | ------ |
```

One row per item in `tasks`.

## Extraction Rules

- **Purpose** — Extract from `tasks[*].purpose`. Truncate to 80 characters if longer.
- **Starting files** — Extract `tasks[*].filesToRead` as a compact comma-separated list of basenames (stripping a shared directory prefix). Render `none` when empty.
- **Suggested outputs** — Extract `tasks[*].filesToWrite` the same way. Render `none` when empty.
- **Skills** — Extract `tasks[*].skills` joined with `,`. Render `none` when empty.

## Execution Plan

1. Parse input as JSON and verify it is a canonical packet root with a non-empty `tasks` array.
2. If validation fails, return `BLOCKED: display-tasks requires canonical task-packet JSON output.`
3. Extract columns per [Extraction Rules](#extraction-rules) for each task.
4. Emit only the table per [Output](#output).

## Guardrails

- Never render `DETAILS`, `CONTRACTS`, `EXECUTION INSTRUCTIONS`, `VERIFICATION`, or `EXPECTED OUTPUT` in the output.
- Never add commentary, summaries, or explanations outside the table.
- Do not modify or execute packet contents; the orchestrator owns workflow decisions.
- Preserve the packet `slug` unchanged in memory without rendering it in the table.
