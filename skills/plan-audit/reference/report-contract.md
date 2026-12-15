# Plan Audit Report Contract

Publish one UTF-8 Markdown file under `.audit/<epoch-ms>-<slug>.md` containing these seven sections in order:

1. **Audit Identity and Provenance** — Audit ID, timestamp, resolved `planDir` and `proposalDir`, proposal metadata facts (`status`, `readiness`, `source-documents`), SHA-256 input manifest, and fresh `collect-skills` command and digest.
2. **Overall Disposition** — Rollup status computed strictly by precedence: `BLOCKED` > `FAIL` > `CONDITIONAL PASS` > `PASS`.
3. **Proposal Compliance** — Check disposition, deterministic results, and semantic traceability findings.
4. **Task Structure and Slicing** — Check disposition, schema/DAG/parity results, and `task-contract` slicing/handoff findings.
5. **Skill Assignment** — Check disposition, fresh collector reconciliation results, and semantic fit findings.
6. **Evidence Gaps and Open Questions** — Unresolved uncertainties surfaced from the proposal or plan without resolving them.
7. **Remediation Handoff** — Bounded `plan-writer` targets keyed by exact finding IDs (or `None.` on `PASS`).

## Finding Format and Statuses

Every diagnostic records:
- **ID:** Stable identifier (`<FAMILY>-<CRITERION>-<HASH>`, where family is `PC` for proposal compliance, `TS` for task structure/slicing, `SA` for skill assignment, or `INT` for snapshot integrity).
- **Status:** `PASS`, `CONDITIONAL PASS`, `FAIL`, `BLOCKED`, `WARNING`, or `NOT OBSERVABLE`.
- **Location:** Exact file, section, or `tasks[i].<field>` path.
- **Expected vs. Observed:** Concrete contract requirement and actual observed content.
- **Impact & Bounded Target:** Why it matters and which field in `tasks.json` (or upstream `PROPOSAL.md`) needs attention.

## Disposition Rules

- **`PASS`:** All deterministic and semantic checks succeeded with no warnings or violations.
- **`CONDITIONAL PASS`:** Only non-blocking `WARNING` findings remain.
- **`FAIL`:** One or more concrete contract, traceability, slicing, or skill-fit violations exist.
- **`BLOCKED`:** Missing required baseline/plan inputs, failed fresh collector run, or detected SHA-256 input drift.
