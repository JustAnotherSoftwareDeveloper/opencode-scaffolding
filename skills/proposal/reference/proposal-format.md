# Proposal Format

`PROPOSAL.md` answers engineering review questions in a single predictable sequence from decision down to verification and provenance.

## Required H2 Order

Include these eight H2 headings **exactly once**, with exact wording and in this order:

1. `Table of Contents` — Links to every other H2 in document order (never links to itself). Include H3 entries only for major technical workstreams.
2. `Recommendation` — The chosen design and its boundary.
3. `Technical Rationale` — Evidence, decisive constraints, invariants, and trade-offs.
4. `Questions` — Explicit `Assumption:`, `Evidence Gap:`, and `Open Question:` records.
5. *(Optional domain H2s — e.g., `Security and Reliability`, `Migration Strategy` — permitted **only** between `Questions` and `Options Considered`, and only when they add substantial decision-relevant depth.)*
6. `Options Considered` — Credible alternatives compared on parallel axes.
7. `Implementation Details` — Concrete affected components, interfaces, invariants, and failure modes.
8. `Verification Criteria` — Observable tests, inspections, or metrics proving completion.
9. `Sources` — 1:1 internal links to copied sources plus any external references.

Use Title Case for all non-core headings (optional H2s and H3s), preserving identifier and acronym casing (`lint-md`, `SQLite`, `CLI`, `PROPOSAL.md`).

## What Each Section Must Deliver

### Recommendation
Lead with the selected architecture or behavior in the first two sentences. Name the motivating problem, affected system boundary, decisive constraint, key trade-off, and non-goals directly in this narrative — do not add a separate Problem/Goals H2 section. A reviewer should be able to read `Recommendation` alone and state exactly what changes and what stays untouched.

### Technical Rationale
Show *why* the recommendation follows from evidence and constraints rather than preference. Call out:
- affected invariants and upstream/downstream dependencies;
- option-evaluation criteria (what drove the choice — distinct from completion tests in `Verification Criteria`);
- concrete objections or failure modes the design accepts and why they are tolerable;
- if external/prior-art research informed the choice, a brief summary of the research boundary, decision-driving findings, contrary evidence, and which claims are external facts vs. local design choices (linking the copied `research/` files rather than pasting them).

### Questions
Use only these three exact prefixes (write `None.` under a label when none apply):
- **`Assumption:`** An unverified dependency or default the design relies on (e.g., *"Assumption: Existing `.proposals/` directories are read-only history and do not need backfill."*).
- **`Evidence Gap:`** Material evidence that repository inspection or external research could not establish. State explicitly whether it blocks `decision-ready`.
- **`Open Question:`** A residual engineering or product choice that genuinely requires a human decision. Include the viable choices and the consequence of deferring it. Never park a researchable codebase fact as an `Open Question:`.

### Options Considered
Compare only credible alternatives — skip strawmen. Use parallel subsections (`### Option Name`) with consistent bullets (`Differentiator`, `Consequence`, `Disposition`) so readers compare apples to apples without Markdown tables.

### Implementation Details
Specify the concrete engineering boundary for `plan-writer` or `decomposer` — exact files, symbols, schemas, CLI flags, preserved invariants, migration/compatibility behavior, failure behavior, and verification dependencies. See [Implementation Format](implementation-format.md).

### Verification Criteria
Map every intended outcome to an observable completion check: test suite command, linter/schema check, benchmark/metric, or specific code/design inspection. Do not confuse option-selection criteria ("simpler to maintain") with verifiable completion criteria ("`bun test` passes with new fixture coverage for X").

### Sources
List every copied source once with a descriptive relative link matching frontmatter `source-documents` (for example, `- [Current linter boundary](./analysis/current-linter-boundary.md)` rendered verbatim as a Markdown list item). Add external URLs separately when cited; never fabricate missing authors, dates, or URLs.

## Proportional Depth

Scale detail to decision risk — never pad a simple proposal or under-specify a complex one:

- **Short proposal:** Tight 1-paragraph `Recommendation` and `Technical Rationale`, 1–2 concrete alternatives, compact `Implementation Details`, no optional domain H2s.
- **Standard proposal:** Multiple affected components under `Implementation Details`, explicit compatibility and test dependencies, typed `Questions`.
- **Complex proposal:** Optional domain H2s (security, performance, migration/rollback, failure modes) between `Questions` and `Options Considered`, with concrete thresholds and recovery behavior.
