---
name: planning-pipeline-architecture
description: "Use as planning reference for analysis, proposal, plan, and audit handoffs."
selection:
  role: reference
  tags:
    inputs: [planning workflow question]
    outputs: [lifecycle and handoff guidance]
    topics: [analysis proposal plan audit lifecycle]
    constraints: [passive planning reference, non-transitive]
  use_when: [planning work needs lifecycle, audit, or handoff guidance]
  not_for: [performing analysis, proposals, plans, audits, or fixes directly]
class: planning
---

# Planning Lifecycle And Handoffs

This reference describes planning states, artifacts, owners, and handoffs across
analysis, proposal, plan, and audit work.

## Owners And Boundaries

- `proposal` owns the recorded decision, its source evidence, and the authoritative
  proposal baseline.
- `plan-writer` owns source-based plan publication and ordinary bounded correction in
  standalone or proposal-linked mode.
- `plan-audit` owns an independent, read-only audit report when an explicit audit is
  requested. It does not repair findings, approve work, or create an automatic
  obligation.
- A proposal link adds decision context and constraints rather than approval or
  execution authority.
- This planning reference is passive and non-transitive. It grants no execution,
  tool, write, delegation, skill-loading, approval, or completion authority.

## Direct Selection Guidance

- Analysis concerns assessment, conclusions, comparisons, recommendations, and
  uncertainty resolution.
- Proposal concerns a durable decision record and its evidence.
- `plan-writer` concerns source-preserving task planning from source documents,
  standalone or linked to a proposal.
- `plan-audit` concerns an independent, read-only audit report; audit is optional and
  occurs only on an explicit request.
- A proposal link supplies decision context and constraints, not approval or execution
  authority.
- Assumptions, evidence gaps, open questions, and source evidence remain labeled
  through later stages.
- Stages remain independently selectable; the full lifecycle is not required.

## Profile Contract

Describe the lifecycle with grouped tags, aliases, `use_when`, and `not_for` values
that distinguish planning references from executable neighbors.
Keep values task-grounded, discriminative, concise, stable, discoverable,
non-redundant, and scoped.

## References

- [Analysis Only](./reference/analysis-only.md)
- [Proposal Only](./reference/proposal-only.md)
- [Plan Only](./reference/plan-only.md)
- [Analysis To Proposal](./reference/analysis-to-proposal.md)
- [Analysis To Plan](./reference/analysis-to-plan.md)
- [Proposal To Plan](./reference/proposal-to-plan.md)
- [Analysis To Proposal To Plan](./reference/analysis-to-proposal-to-plan.md)
- [Proposal-Derived Audit Lifecycle](./reference/proposal-derived-audit-lifecycle.md)

## Self-Validation

- Confirm the proposal-derived audit lifecycle and direct plan-only boundary remain
  represented in the references.
- Confirm no execution or side-effect authority appears.

## Docs

See the [lifecycle workflow index](./reference/README.md).
