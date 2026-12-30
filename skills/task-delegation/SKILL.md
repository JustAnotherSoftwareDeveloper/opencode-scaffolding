---
name: task-delegation
description: "Use when constructing one worker packet from a canonical task, dispatching one worker subagent, and validating its schema-governed report."
selection:
  role: owner
  tags:
    actions: [construct packet, dispatch worker, validate worker report]
    inputs: [selected canonical task, optional retry context, worker report]
    outputs: [one worker packet, validated worker report]
    topics: [task orchestration, task delegation, result validation]
  use_when: [one selected task must be dispatched to worker and its report validated]
  not_for: [decomposing a request into multiple tasks]
class: inline
---

# Task Delegation

Reloadable per-task checklist for building one plaintext `worker` packet from a canonical `.tasks/*.json` task, dispatching one `worker` via `subagent`, and validating its delivered `<subagent>` message against `~/.config/opencode/schemas/worker-result.schema.json` and the `## Deliverable` boundary.

## Worker Packet Format

Map one selected canonical task into these nine sections, using `None` for explicitly empty lists:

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

- Populate `## CONTRACTS` from the task's `contracts`, plus any relevant `planningContext.sharedContracts` and predecessor `## Deliverable` handoffs (`None` if none apply).
- Treat `FILES TO READ` as minimum starting context and `FILES TO WRITE` as strong suggestions allowing minor, reconciled purpose-preserving adjustments.
- Require `SKILLS` to contain exactly one `class: operation` owner plus zero to three passive `class: documentation` skills. Never silently substitute or add a second `operation` owner.
- Minor path or read clarifications may be applied in the transient dispatch packet without editing `.tasks/*.json`. After dispatch, `PURPOSE`, `DETAILS`, `CONTRACTS`, `EXECUTION INSTRUCTIONS`, `VERIFICATION`, `EXPECTED OUTPUT`, and the assigned `operation` owner are authoritative.

## Dispatch & Retry Boundary

- **New task:** Call `subagent` targeting `worker` in a fresh session with a short `description` and the complete plaintext packet. Dispatch strictly one worker at a time (never parallel, never another subagent type). Because `subagent` runs in the background and returns `sessionID` immediately, record `sessionID`, dispatch nothing else, and end your turn to wait for OpenCode's `<subagent>` message when `worker` goes idle (the immediate `sessionID` response is an acknowledgement, not a report).
- **Bounded within-task retry:** For a malformed report, missed verification check, or minor adaptation that preserves all authoritative fields and the same `operation` owner, continue that `worker` session by passing its `sessionID` to `subagent` (or start a fresh session if the context is degraded) and yield again.
- **Broken slice or wrong owner:** Never swap `operation` owners inline; trigger corrective re-decomposition via `dispatch-decompose`.

## Result Validation

When the `<subagent>` message arrives, read `~/.config/opencode/schemas/worker-result.schema.json` and check both parts of the response:

1. One fenced `json` block strictly conforming to the schema (`status`, `summary`, `skillsLoaded`, `readsReliedOn`, `fileChanges`, `verification`, `deviations`, `blocker`, `unblockCondition`).
2. A `## Deliverable` heading whose raw body matches `EXPECTED OUTPUT` (non-empty for `COMPLETE`/`PARTIAL`; `None` for `BLOCKED`). Treat everything after the first `## Deliverable` heading as opaque payload.

Verify semantic consistency:

- `skillsLoaded.owner` matches the assigned `operation` owner (for `COMPLETE`/`PARTIAL`), no second `operation` owner was loaded, and any added passive `documentation` or `planning` skills are recorded in `skillsLoaded` and `deviations`.
- `fileChanges` reconciles every suggested `FILES TO WRITE` target and every actual created, modified, or deleted path.
- `verification` accounts for every declared check, and `COMPLETE` does not contradict a `FAIL` check or empty deliverable.

A malformed response is not a deliverable. Preserve the exact original response and precise diagnostics (missing JSON block, schema errors, missing `## Deliverable`, failed reconciliation, or status/payload contradiction), then retry via `sessionID`. Never translate malformed output into a valid report or infer task completion.

## Execution Steps

1. Select one task in dependency order (plus any predecessor handoff summaries or transient retry context).
2. Map its canonical fields into the nine-section plaintext packet above (`None` for empty lists).
3. Dispatch one `worker` via `subagent` (fresh session for a new task; pass `sessionID` for a bounded retry), record `sessionID`, and yield your turn until the `<subagent>` message arrives.
4. Read `~/.config/opencode/schemas/worker-result.schema.json` and validate the delivered JSON block, semantic reconciliation, and `## Deliverable` boundary.
5. If malformed, preserve the exact original response plus diagnostics for supervisory retry via `sessionID`; when valid, continue orchestration using the full report.
