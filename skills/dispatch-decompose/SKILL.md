---
name: dispatch-decompose
description: "Use when dispatching a user request or corrective feedback to the decomposer subagent and validating its returned .tasks path."
selection:
  role: owner
  tags:
    actions: [dispatch decomposition, corrective decomposition]
    inputs: [effective request context, clarifications, focused correction feedback]
    outputs: [relative tasks path]
    topics: [task orchestration, task decomposition]
  use_when: [the orchestrator must invoke decomposer to publish a canonical .tasks packet]
  not_for: [decomposing tasks directly, executing an individual task packet]
class: inline
---

# Dispatch Decompose

Reloadable checklist for invoking the dedicated `decomposer` subagent (which runs `breakdown-tasks`), validating its report against `~/.config/opencode/schemas/worker-result.schema.json`, and extracting the published workspace-relative `.tasks/*.json` path.

## Decomposer Prompt Format

```text
## REQUEST
<full effective user request verbatim — resolve prior-turn references before dispatching>

## REFERENCED FILES
<explicit file paths from the request, or None>

## CLARIFICATIONS
<user answers from the question tool when re-decomposing after clarification; omit if none>

## CORRECTION FEEDBACK
<concise diagnosis of the structural defect on corrective re-decomposition; omit on initial pass>
```

## Execution Steps

1. **Build the prompt.** Place the full effective user request verbatim under `## REQUEST` (never compress or omit requirements). List explicit request file paths under `## REFERENCED FILES` (or `None`). Include `## CLARIFICATIONS` and/or `## CORRECTION FEEDBACK` only when applicable without altering user intent.
2. **Invoke `decomposer` once.** Call the `task` tool targeting `decomposer` with a short description and the prompt above. Never invoke `worker` or launch parallel subagents. Let `decomposer` run `breakdown-tasks` and `init-task-packet` (never fabricate timestamps).
3. **Validate the report envelope.** Read `~/.config/opencode/schemas/worker-result.schema.json` and confirm the response begins with one fenced `json` block conforming to the schema, followed by `## Deliverable`. If malformed, preserve the exact original response and precise diagnostics; do not guess a path or fabricate completion.
4. **Check status and extract the path.**
   - **`BLOCKED`:** Stop and evaluate `blocker` and `unblockCondition` (or clarify with the user if user-owned).
   - **`PARTIAL`:** Reject — decomposition requires `COMPLETE`.
   - **`COMPLETE`:** Trim everything after the first `## Deliverable` heading, verify it is a single workspace-relative `.tasks/*.json` path (no backticks or commentary), then read and review that file against repository reality.

## Guardrails

- Pass the complete original request verbatim into `## REQUEST`; never silently narrow or rewrite user intent.
- Never fabricate epoch-millisecond timestamps; `init-task-packet` generates the timestamp prefix.
- Invoke only `decomposer` and at most one subagent per dispatch.
- Never accept `PARTIAL`, `BLOCKED`, or malformed envelopes as valid decomposition output.
