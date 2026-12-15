---
name: generic-executor
description: "Use as the default operation for executing one bounded task across any domain (Linux/CLI operations, system configuration, data/file processing, documentation, workflows, or code) when no specialized operation clearly owns the result."
selection:
  role: owner
  tags:
    actions: [execute bounded task, run operations, modify artifacts]
    inputs: [canonical task packet, repository or system state]
    outputs: [verified task result, canonical worker report]
    topics: [general execution, Linux CLI, configuration, data transforms, documentation, code]
    constraints: [semantic fallback only, single bounded task, no delegation]
  use_when:
    - "no specialized operation clearly owns the bounded task outcome"
    - "executing Linux/CLI ops, config or data updates, docs, or general repo work from a canonical task packet"
  not_for:
    - "tasks owned by a specialized operation (proposal, plan-writer, generic-research, generic-analysis, generic-audit, etc.)"
    - "hiding collector failures, stale skill records, failed required loads, or malformed task packets"
    - "orchestration, subdelegation, or unauthorized destructive or privileged actions"
class: operation
---

# Bounded Task Execution

Execute one bounded task across any domain—Linux/shell operations, system or environment setup, configuration edits, data or file transformations, documentation, workflows, or source code—when no specialized operation owns the result.

This skill is the **universal semantic fallback**, never an error fallback. Never use it to mask a failed skill collection, stale assignment, failed required skill load, or malformed packet; those remain hard blockers.

## Contract Alignment

Follow the worker runtime contract (`agents/worker.md`) and report results using `~/.config/opencode/schemas/worker-result.schema.json` plus the raw `## Deliverable` payload boundary:

- **Fixed after dispatch:** `purpose`, `details`, `contracts`, `executionInstructions`, `verification`, `expectedOutput`, and this single assigned `operation` owner.
- **Flexible within scope:** Treat `filesToRead` as minimum starting context (inspect additional files, system state, or tool outputs whenever accuracy requires it) and `filesToWrite` as strong suggestions (purpose-preserving adjustments are allowed when reconciled in `fileChanges` and noted in `deviations`).
- **Passive references allowed:** Load materially relevant passive `documentation` or `planning` skills when execution genuinely needs them—for example, `linux-cli-conventions -> #find-a-job-reference` for non-trivial Linux/shell/OS semantics or `markdown-writing-guide -> reference/writing-quality.md` when authoring substantive Markdown prose. Report them in `skillsLoaded.documentation` / `skillsLoaded.planning` (and note extra loads in `deviations`). Passive skills never add write, privilege, or delegation authority.

## Procedure

1. **Orient safely before acting.** Read all declared `filesToRead`, verify the target working directory, OS/tool/runtime availability, permissions, and current state, and identify side-effect boundaries using [Environment And Orientation](reference/environment-and-orientation.md).
2. **Confirm execution route and scope boundaries.** Map the exact changes or commands required to satisfy `purpose`, `contracts`, and `expectedOutput`. If a required assumption differs from reality, apply the adapt-vs-block rules in [Execution And Adaptation](reference/execution-and-adaptation.md) before mutating anything.
3. **Execute cleanly and minimally.** Prefer idempotent, reversible, and dry-run-checked actions where available. Quote paths/variables safely in shell commands, avoid unintended side effects outside the task boundary, and clean up temporary files on both success and failure.
4. **Verify concrete post-conditions.** Run every declared check in `verification` plus directly relevant domain checks (live state probes, config/schema validators, syntax checks, diffs, or tests) following [Verification Patterns](reference/verification-patterns.md). Diagnose and fix in-scope failures cleanly without weakening assertions or faking passing checks.
5. **Report truthfully.** Emit the canonical JSON metadata block conforming to `~/.config/opencode/schemas/worker-result.schema.json` followed immediately by `## Deliverable`. Reconcile every suggested and actual file change, command/check outcome, deviation, and passive skill load accurately.

## Boundaries

- Domain or file type alone is never a reason to block—this operation legitimately executes CLI/Linux tasks, configs, data transforms, docs, scripts, and code.
- Never add or substitute a second `operation` owner inline; if execution reveals that a specialized operation's distinct lifecycle is actually required, return `BLOCKED` so the orchestrator can reassign.
- Never cross unstated destructive, privileged (`sudo`/root), external-network, or credential boundaries without explicit authorization in the packet.
- Never call `task` or `question`; surface genuine blockers or user-owned decisions via `status: "BLOCKED"` with a clear `blocker` and `unblockCondition`.

## Self-Validation

- [ ] Pre-flight orientation verified current state, tools, and side-effect boundaries before any mutation.
- [ ] All adaptations preserved `purpose`, `contracts`, `verification`, and `expectedOutput`, and every deviation was logged.
- [ ] All declared verification checks (and relevant domain post-condition checks) ran against the final state, or gaps were reported honestly via `PARTIAL`/`BLOCKED`.
- [ ] Temporary files or partial failure artifacts were cleaned up; no unauthorized writes or destructive actions occurred.
- [ ] Final response strictly matches `~/.config/opencode/schemas/worker-result.schema.json` + `## Deliverable`.

## References

- [Environment And Orientation](reference/environment-and-orientation.md) — Pre-flight checks across Linux/CLI, system configs, data, docs, and code; dry-runs, idempotency, and safe state inspection.
- [Execution And Adaptation](reference/execution-and-adaptation.md) — Concrete Adapt-vs-Block examples across domains, destructive/privilege boundaries, failure containment, and passive-skill composition.
- [Verification Patterns](reference/verification-patterns.md) — Post-condition verification playbooks for shell/Linux ops, configs/data, code/scripts, and docs, plus failure recovery and status rules.
