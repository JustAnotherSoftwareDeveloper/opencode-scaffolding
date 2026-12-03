---
name: display-tasks
description: "Use when rendering canonical breakdown-tasks output as a concise Markdown summary table."
selection:
  role: owner
  tags:
    actions: [render]
    inputs: [canonical task JSON]
    outputs: [Markdown summary table]
    topics: [task summaries]
  use_when: [canonical task JSON needs a safe user-facing summary]
  not_for: [changing task JSON or executing tasks]
class: inline
---

# Display Tasks

Render canonical `breakdown-tasks` output into a Markdown table with only safe user-facing fields.

## Input

Accept exactly one canonical `breakdown-tasks` JSON object,
including its author-selected packet slug. Do not restate or
locally validate slug grammar.
The `tasks` array must contain task objects with `purpose`, `context`, `filesToRead`, `filesToWrite`, `skills`, `executionInstructions`, and `expectedOutput`.
Reject plaintext packets, bare JSON arrays, single task objects, and non-canonical fields.

## Output

A single Markdown table with no surrounding commentary.

### Output Format

```markdown
| Purpose | Starting files | Suggested outputs | Skills |
| ------- | -------------- | ----------------- | ------ |
```

One row per item in `tasks`.

## Extraction Rules

- **Purpose** — Extract from `tasks[*].purpose`. Truncate to 80 characters if longer.
- **Starting files** — Extract `tasks[*].filesToRead` into a compact comma-separated
  list of basenames. Strip paths to basenames when they share a common prefix.
  If empty or absent, render `none`.
- **Suggested outputs** — Extract `tasks[*].filesToWrite` the same way.
  If empty or absent, render `none`.
- **Skills** — Extract `tasks[*].skills` and join elements with `,`.
  If empty or absent, render `none`.

## Execution Plan

1. Parse input as JSON.
2. Verify `tasks` is a non-empty array.
3. Reject the input with `BLOCKED: display-tasks requires canonical breakdown-tasks JSON output.` if any check fails.
4. Extract fields per [Extraction Rules](#extraction-rules) for each task.
5. Produce output per [Output Format](#output-format).

## Guardrails

- Never render `## DETAILS`, `## EXECUTION INSTRUCTIONS`, `## VERIFICATION`, or `## EXPECTED OUTPUT` in the table body, headers, or any accompanying text.
- Never render full packet bodies — only the extracted columns.
- Never add commentary, summaries, or explanations outside the table.
- Do not own workflow decisions, task state, or delegation logic.
  The delegator decides when to call this skill.
- Do not modify or execute the packet contents.
  This is a rendering helper only.
- Do not accept non-canonical packet shapes.
- Preserve the packet slug unchanged in memory. Do not render it until the repository
  maintainer decides its display policy.
- Do not normalize arrays, single task objects, or plaintext packets.
