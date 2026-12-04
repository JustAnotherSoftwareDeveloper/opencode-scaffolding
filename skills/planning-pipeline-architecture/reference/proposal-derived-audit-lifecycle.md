# Proposal-Derived Audit Lifecycle

`proposal-derived-audit-lifecycle` — `proposal`, `plan-writer`, `plan-audit` —
describes the optional audit, correction, and follow-up review states for a
proposal-derived plan.

**Use when:** A recorded proposal decision is the baseline for a plan whose
publication, optional audit, bounded correction, and optional follow-up review must
remain distinct.

## Passive Boundary

This reference names states, artifacts, owners, and transitions only. It is passive
and non-transitive: it grants no execution authority, executable steps, tools,
writes, delegation, skill loading, approval, or completion authority.

`plan-audit` remains an independent, read-only report owner. `plan-writer` remains
the only owner of a bounded plan correction and revised plan. Every audit report is
external to the audited inputs and located under the repository-root `.audit/`. A
finding does not authorize a repair, and an audit pass does not authorize approval.
An audit report is bound to the immutable snapshot and its manifest; manifest
agreement establishes integrity, not correctness, approval, or execution authority.

## Forward States And Transitions

- **Proposal recorded** — `proposal` owns the decision record, supporting evidence,
  source labels, and authoritative proposal baseline. The proposal workspace and
  its canonical decision sections together form the artifact. A stable
  baseline does not authorize planning.
- **Proposal authorization confirmed** — the decision authority owns the transition
  to planning. It requires either a recorded accepted lifecycle state or
  `decision-ready` plus explicit planning authorization from the recorded
  `decision-owner`. Publication, validation, `review-ready`, baseline stability,
  recency, and invocation do not cause this transition.
- **Plan authored** — `plan-writer` owns the proposal-derived plan snapshot. The
  plan workspace, `tasks.json`, `tasks.md`, copied sources, and proposal traceability
  are the artifacts. Publication does not, on its own, enter an audit state or
  create an audit obligation; the published plan may remain the terminal artifact of
  this path.
- **Audit requested** — `plan-audit` owns the audit handoff only after an explicit
  audit request. An explicit audit request is the only audit trigger. The artifact is
  an exact plan workspace, proposal baseline, task packet, and assignment context
  identified for independent review. Its report is external to the audited inputs
  and under repository-root `.audit/`. The state has two permitted report outcomes:
  **Audit passed** or **Audit findings**.
- **Audit passed** — `plan-audit` owns the external UTF-8 Markdown audit report with
  an overall `PASS` disposition and no finding handoff. A pass creates no correction,
  approval, or follow-up obligation; any later review requires a new explicit
  request.
- **Audit findings** — `plan-audit` owns the external report under repository-root
  `.audit/`, with stable finding IDs, check dispositions, evidence gaps, and
  remediation impact. The handoff names finding IDs only; the report does not change
  the audited plan.
- **Bounded plan-owned correction** — `plan-writer` owns correction of the existing
  plan workspace's `tasks.json` and `tasks.md`. A finding-driven correction is
  bounded by the exact finding IDs, proposal decision, source evidence, and stated
  impact. Correction does not require an audit report, a proposal baseline, or a re-audit.
  The same path covers ordinary in-place correction when no audit exists: it
  remains limited to the plan-owned files and preserved source context. The audit
  report remains immutable. The plan's copied sources and proposal context are preserved,
  and the correction does not expand the proposal scope or replace its decision.
- **Revised plan** — `plan-writer` owns the revised snapshot in that same existing
  plan workspace, with its proposal and source traceability preserved. Publication of
  the revised snapshot does not enter an audit state and does not create a re-audit
  obligation.
- **Optional follow-up review** — an optional independent follow-up review occurs
  only on a new explicit request naming the revised immutable snapshot. `plan-audit`
  owns the new external report against the revised immutable snapshot, stored under
  repository-root `.audit/`. `plan-audit` remains read-only and does not apply or
  self-certify the correction. The reviewed state returns to **Audit passed** or
  **Audit findings** only for the requested review; without a new request, the
  revised plan remains unchanged and no report is created.

## Evidence Labels And Handoff Shape

- `Proposal-derived:` identifies requirements, decisions, constraints, and
  verification criteria inherited from the proposal.
- `Source-derived:` identifies evidence and constraints inherited from source
  documents.
- `Assumption:` identifies unverified material.
- `Open Question:` identifies an unresolved decision for the responsible engineer.
- `Evidence Gap:` identifies missing material evidence rather than an inferred fact.
- An audit finding preserves its stable finding ID, exact needed input, and impact.
  The impact states which state or artifact cannot advance and keeps the fix bounded.

## Blocked Upstream-Decision Handoffs

Each blocked state preserves a named owner, an exact needed input, and an impact.
The planning reference does not infer a substitute input or transition.

- **Changed proposal decision** — owner: `proposal`; needed input: the revised
  authoritative proposal section, decision delta, and supporting evidence identity;
  impact: the existing plan snapshot is stale for audit and cannot enter a
  plan-writer fix until a new proposal baseline is available. A requested audit or a
  finding-driven correction remains blocked until then; no automatic audit obligation
  follows from the change.
- **Missing evidence** — owner: `proposal`; needed input: the named source path or
  an explicit `Evidence Gap:` disposition identifying what is unavailable;
  impact: the affected decision, plan traceability, or audit criterion remains
  blocked and no claim can be promoted from `Assumption:` to evidence. A requested
  audit or a finding-driven correction that depends on the missing evidence remains
  blocked.
- **Baseline drift** — owner: `plan-audit`; needed input: the authoritative
  proposal baseline plus the changed-file identity and manifest/digest evidence;
  impact: the immutable snapshot is not auditable, so no pass or finding-driven fix
  handoff is valid until the baseline and plan context are reconciled. A requested
  audit or a finding-driven correction remains blocked; ordinary plan-owned
  correction is unaffected.
- **Unavailable exact collector-backed capability** — owner: `plan-audit`; needed
  input: a fresh collector-backed record naming the exact `plan-audit` operation,
  class, and `SKILL.md` path required for the audit; impact: a requested audit
  remains pending and blocked, with no fallback assignment, passive planning
  reference, pass, or finding result.

## Direct Non-Proposal Boundary

The direct `plan-only` path remains owned by `plan-writer` and may end at plan
publication when no proposal exists and no audit is requested. It does not inherit
an automatic audit obligation. An explicit audit request is the only condition that
adds an audit handoff to that direct path, subject to the separate audit contract's
required baseline and exact capability evidence.
