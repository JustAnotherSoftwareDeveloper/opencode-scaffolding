# Boundary Review

This file defines how plan-writer authors and accepts the existing packet-root
`boundaryReview` record for a source-based plan. The loaded `task-contract`
documentation skill owns task identity, atomicity, one-result and verification
alignment, dependency and coupling meaning, and traceability. This reference applies
those semantics to the plan request; it does not restate or replace them.

`tasks.json` remains the authoritative plan artifact. `tasks.md` remains its generated
projection, and any draft or planning layer remains authoring history rather than an
alternate source. This reference adds no schema field and no audit or execution gate.
It defines authoring closure only; it does not approve the plan, satisfy `plan-audit`,
authorize execution, or create a dispatch handoff. If this reference conflicts with
the shared task contract or the canonical task-packet schema, those authorities govern.

Related local references are [task-authoring.md](./task-authoring.md),
[workspace-contract.md](./workspace-contract.md),
[writing-integration.md](./writing-integration.md), and [scripts.md](./scripts.md).

## Request-Result Inventory

Build the inventory from the original request, not from the source list, the eventual
task count, or the fields the schema happens to require. Work backward from the
requested outcome: ask what must already be known, decided, produced, or checked before
each candidate result can exist. Treat every action verb and every distinct object of
work as a candidate.

- Include discovery, evidence collection, questions, analysis, findings, decisions,
  recommendations, authored artifacts, changes, verification, review, and reporting.
- Include a necessary intermediate result even when the request names only one final
  deliverable, if another worker could consume or check its short handoff.
- Keep one inventory entry per result. Do not let a final document, shared file, or
  packet container hide separately consumable results.
- Give each entry a closed disposition: represented by one task, split into multiple
  tasks, or not applicable. A `not-applicable` disposition needs a specific,
  source-grounded scope basis; it is not a place to park unresolved candidate work.
- Trace every final task back to an inventory entry, and account for every requested or
  necessary result exactly once.

If the inventory is incomplete, authoring is not ready. Add the missing result rather
than widening a task to absorb it implicitly.

## Per-Task Immediate-Result Mapping

Map every task to exactly one immediate result from the inventory. The task `purpose`
names that result, `expectedOutput` states the concrete artifact or decision, and
`verification` checks the same result. A purpose that names a container such as
"complete the plan", "finish the migration", or "produce the report" does not identify
an immediate result.

- Record each task's immediate result and the predecessor outputs it consumes.
- Do not map one task to several inventory results, and do not leave an inventory result
  mapped to no task.
- When a task's output is itself a usable handoff, make that output concrete enough for
  its consumer to identify and check.
- Treat the mapping as a semantic judgment. Schema-valid fields and aligned wording do
  not prove that a task contains one result.

If a task cannot be described with one immediate result, return to the inventory and
split the work. Do not narrow the title while leaving the compound work in the
instructions.

## Fixed-Predecessor Decisions

Test each candidate boundary with its predecessor outputs assumed fixed and available.
A dependency preserves order; it does not turn two results into one task. For each
candidate, ask:

- Does it still contain another substantial question, decision, change, or deliverable?
- Can part of it be accepted, rejected, retried, completed, or verified without redoing
  the rest?
- Does investigation establish a finding that changes later scope, design, interfaces,
  or acceptance criteria?
- Does it cross from discovery to analysis, analysis to decision, decision to authoring,
  authoring to implementation, or implementation to verification?
- Could another worker consume or check an intermediate result, even as a short handoff
  rather than a requested document?

Record a closed decision for the candidate: split it, or retain it as indivisible. Any
yes or uncertain answer requires a split. Reading an explicitly known source may remain
inside one task, but discovering which sources matter, interpreting them, or producing
meaning from them creates a result.

When results depend on one another, keep both tasks separate. Record the predecessor,
the supplied item, the consumer's use, and the readiness condition. Put the actual
predecessor output path in the consumer's `filesToRead`; a dependency identifier, a
prose gesture toward "prior work", or a path the consumer never reads is not a usable
handoff. Like the dependency, the path must describe the final task set.

Retain coupling as indivisible only when one shared result, one verification boundary,
and a concrete separation harm all apply. Record the shared result, the verification
boundary, and why separating execution, review, retry, or verification would create an
invalid, misleading, or unsafe state. Indivisibility evidence is required only for that
retained case. Missing, ambiguous, contradictory, or merely convenient evidence
requires a split.

## Warning Dispositions And Closure

After mapping, review the whole candidate set for warning signals: multiple action
verbs or lifecycle stages in one task, implementation followed by independently
executable verification, multiple deliverables, a shared container artifact, a
dependency without a usable handoff, or a rationale that only asserts convenience.
Warning closure is complete only when every signal has a final disposition.

- Record a closed disposition for every warning: split, retained as indivisible, or not
  applicable with a specific reason.
- Tie a retained warning to the affected task and its indivisibility evidence.
- Do not leave a warning open, deferred, or unresolved, and do not close it by changing
  only a title or metadata.
- Rework every failed, missing, or contradictory disposition and repeat the review.

A warning signal is a prompt to examine the boundary, not proof of independence. A
skill cannot create, preserve, or cure a boundary, so warnings must be closed before
any skill is assigned.

## Pre-Assignment Review

Review the complete draft before selecting any skills. The draft must still have no
`skills` values; assignment happens only against accepted boundaries. Confirm all of
the following:

- Every inventory result has a closed disposition and appears in the final mapping
  exactly once.
- Each task has one immediate result.
- Fixed-predecessor decisions are recorded, dependencies supply usable handoffs, and
  each consumed predecessor output path appears in the consumer's `filesToRead`.
- Lifecycle stages are separate unless one shared result and one verification boundary
  justify the retained coupling.
- Every warning has a closed disposition.
- Independently executable verification has its own task, unless the check is
  inseparable from producing a valid artifact.
- Each task's purpose, expected output, instructions, and verification address the same
  result.

Proceed to skill assignment only after the complete record is closed and still matches
the draft. If a later assignment step exposes another boundary problem, return to
splitting rather than letting the skill choice change the task scope.

This review is authoring work. It does not run or replace `plan-audit`, create an audit
artifact, or establish execution readiness.

## Final Request-Aware Acceptance

After `tasks.json` is published, structural validation succeeds, and `tasks.md` is
rendered, compare the original request, the `boundaryReview` record now stored in
`tasks.json`, and the final task set. Accept the plan-authoring result only when all of
the following remain closed and agree with the final set:

- request-result inventory coverage and dispositions;
- per-task immediate-result mapping;
- fixed-predecessor decisions and dependency handoffs, including the concrete output
  paths in each consumer's reads;
- warning dispositions; and
- any indivisibility evidence for retained coupling.

Also confirm that the generated `tasks.md` shows the final purposes in order and that
it remains a projection of `tasks.json`, not an independently authored source. A
mismatch returns the affected work to the pre-assignment review or to splitting; do not
repair it by editing titles, adding a rationale after the fact, or silently widening a
task.

For bounded correction, recheck the same record against the corrected `tasks.json`
after the finding-authorized edits and rerender. Reject any boundary change the finding
does not authorize, and block if closure would require editing outside the plan-owned
files.

Final acceptance is authoring closure. It is not an independent audit, a PASS, an
approval, a dispatch decision, or permission to execute. `plan-audit` remains the
separate read-only document check, and the supported execution route still starts from
an accepted `.tasks/` packet.
