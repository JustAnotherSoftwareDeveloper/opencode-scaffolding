---
name: <<skill-name>>
description: "Use when <<orchestrator-trigger-condition>>."
selection:
  role: owner
  tags:
    actions: [<<owned-action>>, verify]
    inputs: [delegation packet]
    outputs: [<<bounded-deliverable>>]
    topics: [<<task-subject>>]
    environments: [OpenCode worker]
    constraints: [declared files, declared skills]
  use_when:
    - an orchestrator delegates <<owned-operation>>
  not_for:
    - interactive orchestration or unbounded discovery
class: delegated
---

# <<Delegated Worker Title>>

<!-- Replace every <<...>> slot and remove this comment before running make check-skill. No Markdown tables (TABLE-001). -->

<<One-sentence summary of the bounded subtask this delegated worker owns.>>

## Input Contract

Read the eight-section delegation packet (`PURPOSE`, `DETAILS`, `FILES TO READ`,
`FILES TO WRITE`, `SKILLS`, `EXECUTION INSTRUCTIONS`, `VERIFICATION`, `EXPECTED OUTPUT`).
Treat `None` as empty and `UNKNOWN — not provided in input` as missing. Return `BLOCKED`
if missing purpose, instructions, or expected output prevents useful work.

## Execution Steps

1. Validate required packet fields and load declared skills.
2. Read listed inputs and execute the bounded task (invoke deterministic scripts via
   `uv run --project <scripts-python-dir> <entry-point> <args>` or
   `bun run --cwd <scripts-node-dir> <script-name> [args]` when applicable; non-zero
   exit returns `BLOCKED`).
3. Run verification checks from `VERIFICATION` and self-validate the deliverable.
4. Return the exact payload requested by `EXPECTED OUTPUT` under `## Deliverable` in the
   canonical worker envelope (`~/.config/opencode/schemas/worker-result.schema.json`).

## Gotchas

- <<Non-obvious failure mode or packet-boundary trap to avoid.>>

## Guardrails

- Work strictly within packet scope and authorized write targets.
- Preserve the envelope defined by `~/.config/opencode/schemas/worker-result.schema.json`
  verbatim; report blockers through `BLOCKED` status with blocker and unblock condition.
