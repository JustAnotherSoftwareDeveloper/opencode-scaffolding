# Report Contract

The report is one UTF-8 Markdown file with these semantic sections, in order:

1. **Audit identity and input provenance** — deterministic audit identity,
   resolved inputs, baseline mode, proposal metadata facts (frontmatter
   status, readiness, owner, source-documents), read-only boundary, complete
   SHA-256 manifest, and the fresh collector command, provenance, digest,
   and array.
2. **Overall disposition** — the rollup independent of proposal status, readiness,
   implementation completion, or approval.
3. **Proposal compliance** — coverage, confidence, traceability criteria, source
   comparison, PROPOSAL.md section and source-documents checks, diagnostics, and
   evidence gaps.
4. **Task atomicity** — structural/schema coverage, conceptual split-test coverage,
   dependency and coupling evidence, diagnostics, and evidence gaps.
5. **Skill assignment** — cardinality, exact fresh-winner reconciliation, inspected
   contracts, contract fit, authority safety, and diagnostics.
6. **Evidence gaps and open decisions** — unavailable, ambiguous, or explicitly
   unresolved evidence without resolving it.
7. **Remediation handoff** — stable finding IDs, bounded plan-owned target,
   correction owner `plan-writer`, and the fresh-audit condition.

Every diagnostic includes its stable ID, status, criterion, location, observed and
expected evidence, impact, and confidence. Its status may be a check disposition
(`PASS`, `CONDITIONAL PASS`, `FAIL`, or `BLOCKED`), `WARNING`, `NOT OBSERVABLE`, or
`HINT`.

`PASS` means that all applicable evidence ran without a warning or violation. A
`CONDITIONAL PASS` has only a non-blocking warning or optional non-observable
criterion. `FAIL` has stable observable contract violations. `BLOCKED` lacks stable
evidence or detected input integrity. `HINT` is a visible non-blocking lexical signal;
it does not participate in check disposition or overall precedence and is not
execution evidence. Visible `HINT` diagnostics therefore do not change a `PASS`.
Overall precedence is `BLOCKED`, `FAIL`, `CONDITIONAL PASS`, then `PASS`.

The report is evidence, not approval, acceptance, readiness, implementation
completion, execution proof, or permission to repair; the audit does not execute plans
or prove execution.
