# Requirements Traceability

The active operation contract and references below define current behavior. The
decision-resolution analyses cited below are copied historical provenance only; they
are not current proposal sections or runtime inputs.

- **Normalized inputs, immutable baseline, and source drift:** [input contract](input-contract.md) and the historical plan-audit policy §Selected immutable-input contract (`decision-resolution-plan-audit-policy.md`).
- **Fresh collector, winning identity, and historical inventory limit:** [operation contract](../SKILL.md) and the historical plan-audit policy §Collector rule (`decision-resolution-plan-audit-policy.md`).
- **External report boundary, sections, overall precedence, and no approval:** [report contract](report-contract.md).
- **Check families, hard-failure boundaries, and exact thresholds:** [check rules](checks.md) and the historical plan-audit policy §Exact dispositions and thresholds (`decision-resolution-plan-audit-policy.md`).
- **Atomicity semantics:** load the `task-contract` documentation skill as the
  operation specifies, then consult its reference index for shared task semantics.
- **Correction owner and no self-repair:** [operation guardrails](../SKILL.md) and the historical plan-audit policy §Remediation and residual input (`decision-resolution-plan-audit-policy.md`).
- **No mutation, reassignment, approval, readiness change, republication, or delegation:** [input contract](input-contract.md) and [report contract](report-contract.md).
- **Acceptance evidence:** the executable parser and its regression tests enforce the active contracts without relying on retired numbered proposal files.

This traceability index is documentation only. It does not authorize edits to the
proposal, source trees, plan, skills, collector inventory, or report consumers.
