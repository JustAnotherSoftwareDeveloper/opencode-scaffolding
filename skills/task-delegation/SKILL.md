---
name: task-delegation
description: "Use when constructing one worker packet from a selected task, dispatching one worker subagent, and validating its schema-governed report."
selection:
  role: owner
  tags:
    actions: [construct packet, dispatch worker, validate worker report]
    inputs: [selected task object, optional retry context, worker report]
    outputs: [one worker packet, validated worker report]
    topics: [task orchestration, task delegation, result validation]
  use_when: [one selected task must be dispatched to worker and its report validated]
  not_for: [decomposing a request into multiple tasks]
class: inline
---

# Worker Packet Construction And Result Validation

Construct one plaintext worker packet from a selected task, dispatch exactly one `worker` subagent (fresh session for a new task, or `task_id` / `session_id` continuation for a bounded within-task retry), and validate the returned report against `~/.config/opencode/schemas/worker-result.schema.json` and the `## Deliverable` boundary.

## Packet Construction

Accept a canonical task object (or loose task notes) and map it into these sections. Use `None` for explicitly empty resource lists and `UNKNOWN — not provided in input` only for genuinely uninferable required values:

```text
## PURPOSE
## DETAILS
## CONTRACTS
## FILES TO READ
## FILES TO WRITE
## SKILLS
## EXECUTION INSTRUCTIONS
## VERIFICATION
## EXPECTED OUTPUT
```

- Reject an ambiguous multi-task object unless one task is clearly selected.
- Populate `## CONTRACTS` from `contracts` (plus any relevant `planningContext.sharedContracts` and predecessor handoff details); use `None` when none apply.
- Preserve explicit reads, writes, skills, instructions, verification, and expected output.
- Treat `FILES TO READ` as minimum starting context and `FILES TO WRITE` as strong suggestions allowing minor, reconciled purpose-preserving adjustments.
- Require `SKILLS` to contain exactly one `class: operation` owner plus zero to two passive `class: documentation` skills. Do not allow silent substitution or addition of a second `operation` owner.
- Before dispatch, the orchestrator may apply minor path/read clarifications in the transient packet without editing the published `.tasks/*.json` file. After dispatch, `PURPOSE`, `DETAILS`, `CONTRACTS`, `EXECUTION INSTRUCTIONS`, `VERIFICATION`, `EXPECTED OUTPUT`, and the assigned `operation` owner are authoritative.

## Dispatch & Retry Boundary

- **New task:** Launch one fresh `worker` subagent via the subagent (`task`) tool with the complete plaintext packet.
- **Bounded within-task retry:** When retrying the same task for a malformed report, missed verification check, or minor adaptation that preserves all authoritative fields and the same `operation` owner, pass the prior `task_id` / `session_id` to resume that worker session (or start a fresh session if the context is degraded).
- **One worker at a time:** Never run parallel workers, and never call any subagent type other than `worker` from this skill.

## Result Validation

Read `~/.config/opencode/schemas/worker-result.schema.json` before assessing a worker response. Every valid report has two parts:

1. One fenced `json` code block strictly conforming to `~/.config/opencode/schemas/worker-result.schema.json` (`status`, `summary`, `skillsLoaded`, `readsReliedOn`, `fileChanges`, `verification`, `deviations`, `blocker`, `unblockCondition`).
2. A `## Deliverable` heading whose raw body is the opaque payload matching `EXPECTED OUTPUT` (non-empty for `COMPLETE`/`PARTIAL`; `None` for `BLOCKED`). Do not parse payload content as envelope metadata.

Verify semantic consistency in addition to schema shape:
- `skillsLoaded.owner` matches the assigned `operation` owner (for `COMPLETE`/`PARTIAL`), and no `planning` skill or second `operation` owner was loaded.
- `fileChanges` reconciles every suggested `FILES TO WRITE` target and every actual created/modified/deleted path.
- `verification` accounts for every declared check, and `COMPLETE` does not contradict a `FAIL` check or empty deliverable.

If validation fails, the malformed response is not a deliverable. Preserve the exact original response and expose precise diagnostics (missing JSON block, schema errors, missing `## Deliverable`, failed reconciliation, or status/payload contradiction) to the orchestrator. Never translate malformed output into a valid report or infer task completion.

## Execution Steps

1. Accept one selected task (and any predecessor handoff summaries or transient retry context).
2. Map its fields into the nine-section plaintext packet above, using `None` for empty lists and `UNKNOWN — not provided in input` only when required data is missing.
3. Dispatch exactly one `worker` via the subagent (`task`) tool (fresh session for a new task; resume via `task_id` / `session_id` for a bounded within-task retry).
4. Read `~/.config/opencode/schemas/worker-result.schema.json` and validate the JSON block, semantic reconciliation, and `## Deliverable` boundary.
5. If malformed, return the exact original response plus precise diagnostics to the orchestrator without altering it into a valid envelope.
6. When valid, return the complete report unchanged.

## Docs

See [reference/README.md](./reference/README.md) for fixture examples illustrating valid and invalid worker reports.
