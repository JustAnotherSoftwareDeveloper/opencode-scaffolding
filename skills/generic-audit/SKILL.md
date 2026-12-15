---
name: generic-audit
description: "Use when explicitly asked to perform an independent, read-only audit or conformance review of a system, configuration, process, document, or repository artifact and publish a report under .audit/."
selection:
  role: owner
  tags:
    actions: [audit, review, verify conformance]
    inputs: [target artifact, system state, audit criteria]
    outputs: [Markdown audit report, severity-ranked findings, disposition]
    topics: [conformance review, security posture, configuration audit, operational audit]
    constraints: [read-only against target, explicit audit request, external report only]
  use_when:
    - "the caller explicitly requests an independent read-only audit or formal review report with findings and a disposition"
    - "no specialized audit skill owns the target scope"
  not_for:
    - "proposal-linked plan audits (plan-audit owns those)"
    - "OpenCode skill workspace conformance reviews (skill-reviewer owns those)"
    - "exploratory framing, root-cause diagnosis, or option trade-offs (generic-analysis owns those)"
    - "fixing defects or mutating the audited target (generic-executor or a specialized writer owns that)"
class: operation
---

# Generic Audit

Perform an independent, read-only audit or formal review of one bounded target—such as a host/Linux configuration, service setup, operational runbook, security/access boundary, dataset, proposal, standalone plan, documentation set, or codebase—against explicit criteria, and publish one durable report at repository-root `.audit/<unix-epoch-milliseconds>-<summary-slug>.md`.

Never modify, repair, or silently normalize the audited target. Audits produce verifiable findings, an explicit overall disposition, and honest coverage limits; any follow-up remediation happens in a separate task or workflow.

## Normalize Input

Identify the **audited target** (paths, host/environment, service, snapshot, or artifact set), the **audit criteria** (explicit specification, policy, contract, checklist, or stated operational baseline), and any **exclusions or access constraints**.

- **Defer to specialized auditors:** If the target is a proposal-linked plan snapshot, defer to `plan-audit`. If the target is an OpenCode skill workspace under `skills/<name>/`, defer to `skill-reviewer`.
- **Interactive sessions (`planner` or direct use):** Confirm scope or criteria with one focused question only if the target or baseline is genuinely ambiguous.
- **Non-interactive packets (`worker`):** Never call `question`. If the target is inaccessible or essential criteria cannot be determined from the packet and target context, return `BLOCKED` with the exact missing input.

## Procedure

1. **Freeze target scope and audit criteria.** Record exact target paths, identifiers, commit/version/timestamp snapshot (when available), and the explicit criteria or invariants being verified. Follow [Audit Methodology](reference/audit-methodology.md) to separate mandatory requirements from advisory best-practice checks.
2. **Verify read-only access and inspection boundaries.** Confirm you can inspect the target without mutating state. Run only read-only inspection commands (for example, `stat`, `diff`, `systemctl cat`, `nginx -T`, `git status`, linters/validators in check-only mode) and record any inaccessible files, hosts, permissions, or runtime states immediately as coverage limits.
3. **Inspect systematically against criteria and negative cases.** Check both positive conformance (does the target implement what the criteria require?) and negative/failure cases (permissions, edge inputs, error paths, stale overrides, drift between declared and active state). Record reproducible evidence (exact path/line, config key, command, and observed output) for every check.
4. **Verify findings, classify severity, and compute disposition.** Separate **Confirmed Findings** (verified defect or criteria violation), **Risks / Observations** (fragile pattern without proven violation), and **Unverified / Out-of-Scope Areas**. Assign severities and overall disposition (`PASS`, `PASS WITH FINDINGS`, `FAIL`, or `INCOMPLETE`) using [Severity And Disposition](reference/severity-and-disposition.md).
5. **Draft and publish the `.audit/` report.**
   - **Prose quality:** Before drafting, load `markdown-writing-guide` via the `skill` tool (in `worker`, record it in `skillsLoaded.documentation` and `deviations` if not pre-declared) and apply `markdown-writing-guide -> reference/writing-quality.md` while preserving all required audit report sections and stable finding IDs.
   - Write one new report directly under repository-root `.audit/<unix-epoch-milliseconds>-<summary-slug>.md` (or `$CWD/.audit/` if outside a git repository; create `.audit/` if absent; never overwrite an existing report) following [Report Format](reference/report-format.md).
6. **Return the result.** Return the relative path to the `.audit/` report along with the overall disposition, finding counts by severity, and any material verification limits (inside `## Deliverable` when running in `worker`).

## Boundaries

- Stay strictly read-only on the audited target—never apply fixes, rewrite configs, restart services, or alter audited files during an audit.
- Never claim `PASS` over unchecked areas; disclose sampling bounds and access/environment limits explicitly.
- Write audit reports only under `.audit/` (never inside `.analysis/` or inside the audited target workspace).
- Do not delegate subagents or turn an audit into a remediation loop.

## Self-Validation

- [ ] No specialized audit skill (`plan-audit`, `skill-reviewer`) owned the requested scope.
- [ ] The audited target remained completely unmodified throughout inspection.
- [ ] Every finding has a stable ID, severity, explicit criterion violated, reproducible observed evidence, impact, and concrete remediation direction.
- [ ] Coverage bounds, sampling scope, and unchecked areas are explicitly disclosed.
- [ ] Overall disposition matches the highest verified severity and coverage completeness rules.
- [ ] The report exists at a new path under repository-root `.audit/<epoch-ms>-<slug>.md`.

## References

- [Audit Methodology](reference/audit-methodology.md) — Criteria-first auditing, read-only verification rules, sampling disclosure, evidence reproducibility, and audit anti-patterns.
- [Severity And Disposition](reference/severity-and-disposition.md) — Severity rubric (`Critical` through `Informational`), overall disposition rules, and escalation criteria.
- [Report Format](reference/report-format.md) — Required `.audit/<epoch-ms>-<slug>.md` structure, stable finding IDs, and worked high-signal vs. vague finding examples.
