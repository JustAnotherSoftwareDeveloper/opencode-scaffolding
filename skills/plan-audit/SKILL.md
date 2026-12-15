---
name: plan-audit
description: "Use when explicitly asked to perform a read-only audit of a proposal-linked plan snapshot against its proposal baseline and publish an external report under .audit/."
selection:
  role: owner
  tags:
    actions: [audit, review]
    inputs: [plan workspace, proposal baseline, task packet]
    outputs: [Markdown audit report]
    topics: [proposal traceability, task slicing, skill assignment]
    constraints: [read-only, immutable snapshot, external report only]
  use_when:
    - a caller explicitly requests an independent read-only audit of a proposal-linked plan
  not_for:
    - creating or editing a plan (plan-writer owns that)
    - routine plan publication or correction without an explicit audit request
    - approving a proposal or executing a plan
class: operation
---

# Plan Audit

Perform an independent, read-only audit of one proposal-linked plan snapshot (`.plans/<epoch-ms>-<slug>/`) against its authoritative proposal baseline (`.proposals/<epoch-ms>-<slug>/`), combining deterministic verification (`scripts/plan_audit.py`) with engineering semantic review, and write one external report under `.audit/`.

Never edit audited files, repair findings, modify proposal status/readiness, or delegate work.

## Normalize Input

Require `planDir` (the `.plans/<id>-<slug>/` directory) and `proposalDir` (the `.proposals/<id>-<slug>/` directory), plus an optional `auditOutput` path under repository-root `.audit/`.

Block before writing if `planDir` or `proposalDir` is missing/invalid, or if a declared `auditOutput` lies outside `.audit/`, lies inside an audited tree, or already exists. See [Input Contract](reference/input-contract.md).

## Procedure

1. **Run the deterministic verifier first.** From the repository root, run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python python \
     ~/.config/opencode/skills/plan-audit/scripts/plan_audit.py \
     --plan-dir "$PLAN_DIR" \
     --proposal-dir "$PROPOSAL_DIR" \
     --json
   ```

   Capture the structured JSON result (pre/post SHA-256 manifest, proposal baseline & source-drift checks, `tasks.json` schema validation, `tasks.md` parity, dependency DAG & predecessor-read checks, and fresh `collect-skills --class operation --class documentation` reconciliation). Never override a deterministic `FAIL` or `BLOCKED` finding.
2. **Load shared task semantics.** Load `task-contract` via the `skill` tool (reconciled against the fresh collector output; in canonical worker execution, use it when already declared and loaded) and consult `task-contract -> reference/slicing-and-granularity.md`, `task-contract -> reference/contracts-and-handoffs.md`, `task-contract -> reference/skill-assignment.md`, and `task-contract -> reference/traceability.md`.
3. **Perform semantic engineering review.** Read `PROPOSAL.md`, its copied sources, `$PLAN_DIR/tasks.json`, and `$PLAN_DIR/tasks.md`. Evaluate the semantic criteria in [Check Rules](reference/checks.md):
   - **Proposal compliance:** Does the plan cover the proposal's `Recommendation`, constraints/invariants, `Implementation Details`, `Verification Criteria`, and preserved `Assumption:` / `Evidence Gap:` / `Open Question:` labels without silent scope creep?
   - **Slice quality & handoffs:** Are tasks cohesive, locally verifiable slices per `task-contract` (neither verb-level micro-splits nor bloated monoliths), with concrete `contracts`, runnable `verification`, and usable `dependencies` handoffs?
   - **Semantic skill fit:** Does each task's assigned `operation` owner genuinely own its outcome, and do any assigned `documentation` skills add distinct material value? Inspect a candidate `SKILL.md` whenever collector metadata is ambiguous.
4. **Publish one external report under `.audit/`.** Combine the deterministic evidence (manifest, fresh collector provenance, deterministic findings) with your semantic findings using [Report Contract](reference/report-contract.md), computing overall status by precedence (`BLOCKED` > `FAIL` > `CONDITIONAL PASS` > `PASS`). Write atomically to a new file under repository-root `.audit/<epoch-ms>-<slug>.md` (creating `.audit/` if absent; never overwriting an existing report).
5. **Emit bounded remediation handoff (when findings exist).** List exact finding IDs, affected `taskId`/field locations, and bounded targets for `plan-writer` — without applying edits or triggering a repair automatically.

## Gotchas

- **Strictly read-only on inputs:** Never modify `planDir`, `proposalDir`, or copied sources. If input SHA-256 digests drift during inspection, report `BLOCKED`.
- **Fresh collector only:** Never rely on a stale or cached skill inventory; skill checks require a fresh `collect-skills` run.
- **No self-repair or approval claims:** A `PASS` report records audit evidence for that snapshot only — it does not approve a proposal or authorize execution.

## Expected Output

Write one new UTF-8 Markdown report under `.audit/` containing audit provenance, SHA-256 manifest, overall disposition, all three check families (deterministic + semantic findings), evidence gaps, and bounded `plan-writer` finding handoffs. Return the workspace-relative report path.

## References

- [Input Contract](reference/input-contract.md) — Input paths, `.audit/` output boundary, and SHA-256 snapshot/drift rules.
- [Check Rules](reference/checks.md) — Deterministic script checks vs. LLM semantic review rubric and common defect classes.
- [Report Contract](reference/report-contract.md) — Required report sections, stable finding IDs, status precedence, and remediation handoff format.
- Executable verifier: [`scripts/plan_audit.py`](scripts/plan_audit.py).
