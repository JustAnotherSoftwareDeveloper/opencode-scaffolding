# Proposal To Plan

`proposal-to-plan` - `proposal`, `plan-writer`, `plan-audit` - Traces an authorized proposal decision through a source-preserving plan workspace, an optional audit, and ordinary in-place correction.

**Use when:** A decision record and its supporting evidence require a source-preserving task plan.

## Purpose

This workflow preserves decision evidence through plan publication. The proposal
workspace provides decision context, scope boundaries, requirements, and open
engineering decisions for `plan-writer`. Publication and correction do not require an
audit; an explicit audit request is the only condition that adds an audit handoff.

## Passive Boundary

This reference describes workflow states, artifacts, owners, and handoffs only. It is
passive and non-transitive: it grants no executable steps, tools, writes, delegation,
skill loading, approval, or completion authority. `plan-writer` alone owns plan
authoring and bounded correction. When an audit is explicitly requested, `plan-audit`
is an independent, read-only report owner. The optional audit, correction, and
follow-up states are described in the
[proposal-derived audit lifecycle](./proposal-derived-audit-lifecycle.md).

## Sequence

1. `Proposal recorded` is owned by `proposal` and is represented by the proposal
   workspace, its source set, and its authoritative baseline.
2. `Proposal authorization confirmed` is the required gate before planning; the
   `plan-writer` skill's Initial Creation Input Contract owns the authorization
   conditions and the states that do not cause this transition.
3. `Plan authored` is owned by `plan-writer` and is represented by the plan workspace
   with `tasks.json`, `tasks.md`, and preserved source context.
4. `Plan published` is owned by `plan-writer`. Publication is represented by the plan
   workspace and its task artifacts. Publication does not, on its own, enter an audit
   state or create an audit obligation; the published plan may remain the terminal
   artifact of this route.
5. Audit is optional. An explicit audit request is the only condition that adds an
   audit handoff. On request, `plan-audit` reviews the exact plan snapshot and proposal
   baseline and produces either `Audit passed` or `Audit findings` in a new external
   Markdown report under repository-root `.audit/`:
   - **`Audit passed`:** the report records the pass disposition.
   - **`Audit findings`:** the read-only report identifies bounded remediation by
     stable finding ID and impact; it does not change the audited plan.
   Without an explicit audit request, no audit report is created and no audit state is
   entered.
6. Correction is owned by `plan-writer` and occurs in the same existing plan
   workspace. An ordinary correction edits `tasks.json` and `tasks.md` while
   preserving the plan's proposal and source context; it does not require an audit
   report or a proposal baseline and creates no re-audit obligation. When an audit
   produced findings, the correction remains bounded by the exact finding IDs and
   stated impact. A follow-up review is optional and occurs only on a new explicit
   request naming the revised snapshot; `plan-audit` then produces a new read-only
   report under `.audit/` for that snapshot. Without a new request, the revised plan
   remains unchanged and no report is created. The full state description is in the
   [proposal-derived audit lifecycle](./proposal-derived-audit-lifecycle.md).

## Artifacts

- Proposal workspace.
- Proposal source documents and any additional planning evidence.
- Plan workspace containing `tasks.json` and `tasks.md`.
- External audit report under repository-root `.audit/` when an audit is explicitly
  requested, containing the pass or finding disposition.
- Revised plan snapshot in the same existing plan workspace when a correction exists.

## Notes

- Plan source documents remain preserved within the plan workspace.
- Source-derived constraints remain present in task context.
- Open engineering decisions remain labeled as `Open Question:` in task context.
- Unverified material remains labeled as `Assumption:` in task context.
- Proposal-derived requirements, decisions, constraints, and verification criteria
  retain a `Proposal-derived:` label in plan context.
- A correction preserves the plan's proposal and source traceability.
- Audit findings retain their exact finding IDs and the impact that bounds any
  `plan-writer` fix.
- An audit pass creates no approval, correction, or follow-up obligation; a later
  review requires a new explicit request.
