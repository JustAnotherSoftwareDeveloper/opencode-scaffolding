---
name: planning-pipeline-architecture
description: "Use as a planning reference for stage boundaries, artifact locations, traceability, and handoffs across research, analysis, proposals, plans, audits, and execution."
selection:
  role: reference
  tags:
    inputs: [planning workflow question]
    outputs: [stage boundaries and handoff guidance]
    topics: [research analysis proposal plan audit lifecycle]
    constraints: [passive planning reference]
  use_when:
    - "planning work needs stage selection, artifact boundaries, or handoff guidance"
  not_for:
    - "performing research, analysis, proposals, plans, or audits directly"
class: planning
---

# Planning Pipeline Architecture

Map of the upstream planning stages, their durable workspace directories, and how artifacts hand off from discovery through durable plans into `orchestrator` execution.

## Stage Owners and Artifacts

- **`generic-research` → `.research/<run-id>-<slug>/`** — External/prior-art discovery (`README.md`, `answer.md`, `sources.md`, `claims.md`). Use when external documentation, library behavior, or prior art could change a design choice.
- **`generic-analysis` → `.analysis/<epoch-ms>-<slug>.md`** — Evidence-calibrated problem framing, root-cause, risk, or trade-off assessment. Use when you need clarity before committing to a direction.
- **`generic-audit` → `.audit/<epoch-ms>-<slug>.md`** — Independent, read-only audit of a proposal, standalone plan, system, configuration, or deliverable against explicit criteria when no specialized auditor owns the scope.
- **`proposal` → `.proposals/<epoch-ms>-<slug>/`** — Single durable decision record (`PROPOSAL.md` plus immutable copied sources). Use when a significant design or architectural choice needs explicit trade-offs, affected interfaces, verification criteria, and recorded rationale.
- **`plan-writer` → `.plans/<epoch-ms>-<slug>/`** — Source-preserving, editable task breakdown (`tasks.json` authoritative, `tasks.md` generated, plus copied sources). Works standalone from any source documents or linked to a `PROPOSAL.md`.
- **`plan-audit` → `.audit/<epoch-ms>-<slug>.md`** — Optional, independent read-only review of one proposal-linked plan snapshot. Triggered only on explicit request.
- **`orchestrator` / `decomposer` (`breakdown-tasks`) → `.tasks/<epoch-ms>-<slug>.json`** — Live worker execution. Separate from `.plans/`; `breakdown-tasks` can read a `.plans/.../tasks.json` or `PROPOSAL.md` as a starting blueprint when the user decides to execute.

Stages are independently selectable — start at the lightest stage that fits the work and stop when you have the artifact you need.

## Reference Files

- [Stage Boundaries](reference/stage-boundaries.md) — Practical decision criteria for choosing an entry point, skipping unnecessary stages, and knowing when to go straight to execution.
- [Evidence and Traceability](reference/evidence-and-traceability.md) — How copied sources, `.research/` packets, and `Source-derived:` / `Proposal-derived:` / `Assumption:` / `Evidence Gap:` / `Open Question:` labels carry forward across stages.
- [Audit and Correction Lifecycle](reference/audit-and-correction-lifecycle.md) — Optional read-only `plan-audit`, bounded in-place `plan-writer` edits, follow-up reviews, and upstream proposal changes.
