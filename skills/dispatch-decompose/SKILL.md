---
name: dispatch-decompose
description: "Use when forwarding an effective request or focused correction diagnosis to the decomposer subagent and returning its published .tasks path."
selection:
  role: owner
  tags:
    actions: [dispatch decomposition, corrective decomposition]
    inputs: [effective request context, focused correction feedback]
    outputs: [relative tasks path]
    topics: [task orchestration, task decomposition]
  use_when: [the orchestrator must invoke decomposer with breakdown-tasks and retrieve its .tasks path]
  not_for: [decomposing tasks directly, executing an individual task packet]
class: inline
---

# Dispatch Decompose

Construct one decomposition packet for the `decomposer` subagent running `breakdown-tasks`, launch `decomposer` once, validate its report against `~/.config/opencode/schemas/worker-result.schema.json` and the `## Deliverable` boundary, and return the workspace-relative `.tasks/` path (or a `BLOCKED:` diagnostic).

## Input

Accept the full effective request context as plaintext (resolving any prior-turn references such as "execute it" before invoking this skill). On corrective re-decomposition, include the original request followed by concise, explicit feedback explaining the diagnosed defect without changing the user's intent.

### Decomposition Packet Format

```text
## PURPOSE
Decompose the request into cohesive, verifiable task packets grounded in planning skills and repository evidence.

## DETAILS
<full effective request context, plus focused correction feedback when present>

## FILES TO READ
<explicit source-document paths from the request, or None>

## FILES TO WRITE
.tasks/<timestamp>-<packet-slug>.json (published via init-task-packet)

## SKILLS
breakdown-tasks

## EXECUTION INSTRUCTIONS
Load the breakdown-tasks skill and follow it to produce and validate a canonical task packet conforming to `~/.config/opencode/schemas/task-packet.schema.json`.
Let `init-task-packet` generate the epoch-millisecond timestamp prefix from your chosen packet slug.
Place only the workspace-relative `.tasks/` path in the report's `## Deliverable` section.

## VERIFICATION
- `validate-task-structure` exits 0 against `~/.config/opencode/schemas/task-packet.schema.json`.
- `## Deliverable` contains only the plain, whitespace-trimmed relative `.tasks/<timestamp>-<packet-slug>.json` path (no backticks or commentary).

## EXPECTED OUTPUT
The single workspace-relative `.tasks/<timestamp>-<packet-slug>.json` path under `## Deliverable`.
```

## Execution Plan

1. **Validate context.** If the input is absent, empty, or whitespace-only, return `BLOCKED: dispatch-decompose requires the full original user request.`
2. **Build the decomposition packet.** Use the template above. Insert the effective request verbatim into `## DETAILS` (never compress or rewrite it). Set `## FILES TO READ` to explicit request paths or `None`. Keep `## SKILLS` set to `breakdown-tasks`.
3. **Invoke `decomposer` once.** Call the subagent (`task`) tool targeting `decomposer` with a short description and the complete packet prompt. Never invoke `worker` or more than one subagent.
4. **Validate the report envelope.** Read `~/.config/opencode/schemas/worker-result.schema.json` and verify the response begins with one fenced `json` block conforming to that schema followed by `## Deliverable`. On failure, return `BLOCKED: decomposition subagent returned a malformed result envelope.` along with the original response and diagnostics.
5. **Check status.**
   - For `BLOCKED`: return `BLOCKED: decomposer was blocked — <blocker>. Unblock condition: <unblockCondition>.`
   - For `PARTIAL`: return `BLOCKED: decomposition requires COMPLETE status; decomposer returned PARTIAL.`
6. **Extract and return the path.** Read everything after the first `## Deliverable` heading, trim whitespace, and return it unchanged if it is a workspace-relative `.tasks/*.json` path. Otherwise return `BLOCKED: decomposition deliverable must be a relative .tasks/*.json path.`

## Guardrails

- Always pass the complete original request verbatim into `## DETAILS`; append focused correction feedback only when re-decomposing a diagnosed defect.
- Never fabricate or inject epoch-millisecond timestamps; `init-task-packet` generates the timestamp.
- Never invoke any subagent other than `decomposer`, and launch at most one per invocation.
- Never accept `PARTIAL`, `BLOCKED`, or malformed envelopes as valid decomposition output.

## Docs

Open the [reference directory](./reference/README.md).
