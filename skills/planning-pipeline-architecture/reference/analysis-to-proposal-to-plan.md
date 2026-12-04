# Analysis To Proposal To Plan

`analysis-to-proposal-to-plan` - `generic-analysis`, `proposal`, `plan-writer`, `plan-audit` - Connects assessment, decision recording, source-preserving planning, and optional proposal-derived audit review.

**Use when:** The request begins with material uncertainty, requires a durable decision, and ends with a source-preserving plan.

## Purpose

This workflow preserves the distinction between understanding a problem, deciding on a response, and planning approved work.
Each stage adds its own artifact without replacing any earlier stage's artifact.
The plan stage preserves its sources and proposal traceability in the same plan workspace.
Publication and correction do not require an audit; an explicit audit request is the
only condition that adds an audit handoff.

## Sequence

1. Analysis establishes the evidence-calibrated assessment.
2. The persisted assessment and supporting evidence form proposal sources.
3. The proposal workspace records the decision, trade-offs, requirements, and open engineering decisions.
4. Proposal authorization is confirmed through a recorded accepted lifecycle state,
   or through `decision-ready` plus explicit authorization from the recorded
   decision authority. Recording, validation, `review-ready`, and recency do not
   authorize the transition.
5. The authorized proposal workspace and source evidence form plan sources.
6. The plan workspace records source-preserving tasks and rendered task documentation while
   preserving its proposal and source context.
7. Publication does not, on its own, enter an audit state or create an audit
   obligation; the published plan may remain the terminal artifact of this route.
   Audit review is optional. An explicit audit request is the only condition that adds
   an audit handoff. On request, `plan-audit` produces an independent, read-only report
   under repository-root `.audit/`, recording either a pass or findings. Without an
   explicit audit request, no audit report is created and no audit state is entered.
8. Correction is optional and owned by `plan-writer`. An ordinary correction edits
   `tasks.json` and `tasks.md` in the same existing plan workspace while preserving
   proposal and source traceability; it does not require an audit report or a
   proposal baseline and creates no re-audit obligation. When an audit produced
   findings, the correction is bounded by the exact finding IDs and stated impact.
   An independent follow-up review is optional and occurs only on a new explicit
   request naming the revised snapshot; `plan-audit` then produces a new read-only
   report under repository-root `.audit/` for that snapshot. Without a new request,
   the revised plan remains unchanged and no report is created. See the
   [proposal-derived audit lifecycle](./proposal-derived-audit-lifecycle.md) for the
   full state transitions.

## Passive Boundary

This reference describes stages, artifacts, and handoffs only. It is passive and
non-transitive: it grants no executable steps, tools, writes, delegation, skill
loading, approval, or completion authority. `plan-audit` owns independent read-only
reports; `plan-writer` alone owns bounded plan correction.

## Artifacts

- Persisted analysis document.
- Supporting evidence documents.
- Proposal workspace containing `PROPOSAL.md` with Implementation Details, Verification Criteria, and Questions sections, plus copied sources.
- Plan workspace containing `tasks.json` and `tasks.md`, with preserved proposal and source context.
- Independent audit report under repository-root `.audit/`, external to the audited
  plan, when an audit is explicitly requested; a finding-driven or ordinary revised
  plan remains in the same existing plan workspace.

## Notes

- Each stage retains a different purpose and output contract.
- The analysis artifact supplies reasoning context.
- The proposal artifact supplies the decision record.
- The plan artifact supplies source-preserving task planning.
- The audit artifact is conditional: when an audit is explicitly requested, it is a
  distinct report under repository-root `.audit/` and supplies an independent pass or
  finding disposition. Findings return to a bounded `plan-writer` correction in the
  same existing plan workspace; a follow-up review occurs only on a new explicit
  request.
- Proposal-derived and source-derived context retains its labels across the
  lifecycle; unverified material remains labeled as `Assumption:` and unresolved
  decisions as `Open Question:`.
- Assumptions and open engineering decisions remain traceable across the lifecycle.
