# Analysis Document Format

Write every ordinary analysis to one new Markdown file at:

`$CWD/.analysis/<unix-epoch-milliseconds>-<summary-slug>.md`

## Path And Naming Rules

- Create `$CWD/.analysis/` if it does not exist.
- Generate `<unix-epoch-milliseconds>` from the current clock and derive `<summary-slug>` as a concise lowercase kebab-case slug (`a-z`, `0-9`, single `-`) from the analysis question.
- Never overwrite an existing analysis file; if a path already exists, generate a fresh timestamp.

## Required Six-Section Structure

Keep the six sections in this exact order. Put the direct answer cleanly in `Conclusion` (and keep `Question` + `Scope` tight so a reader reaches evidence and verdict fast). Do not use live Markdown tables if the document is inside a skill workspace; in ordinary `.analysis/` outputs, use clear lists or compact structures that fit the data.

```markdown
# <Concise Analysis Title>

## Question
State the concrete, testable question or decision under analysis.

## Scope
- **Objective:** What decision or clarity this analysis supports.
- **In Scope:** Systems, artifacts, environments, timeframes, or options examined.
- **Out of Scope:** Material exclusions a reader might otherwise assume are covered.
- **Constraints / Decision Criterion:** Fixed requirements and what defines a sound answer.

## Evidence
Group material evidence cleanly and label its epistemic status:
- **Observed:** Direct inspections with exact file paths/lines, commands/outputs, config keys, or timestamps.
- **Reported:** Supplied docs, upstream manuals, or `.research/` bundles (with source paths/IDs).
- **Assumptions:** Unverified premises relied upon.
- **Unknowns / Gaps:** Material facts unavailable during inspection.

## Analysis
- Causal model, option comparison, or failure-mode reasoning linking the evidence to the question.
- Explicit test of the strongest credible alternative or counter-explanation.
- Key trade-offs, risks, or sensitivity conditions (which assumption flips the verdict).
- **Confidence:** `High` | `Moderate` | `Low` — brief justification + exact **Flip Condition** (what observation would reverse or materially alter the conclusion).

## Conclusion
Direct, plain answer to the question in 2–5 sentences, stating the verdict, key qualification, and confidence level.

## Next Actions
Prioritized, concrete actions (smallest reversible step or targeted diagnostic first), naming what uncertainty or risk each action resolves.
```

## High-Signal Vs. Low-Signal Example

**Low-signal (avoid):**

> **Conclusion:** The backup failures appear to be caused by disk or permission issues. Confidence is moderate. We should monitor disk usage and review the script.

**High-signal (preferred):**

> **Conclusion:** Nightly backups on `db-01` have failed since 2026-12-12 because `/var/backups/tmp` is on the 20 GB root volume (99% full from unrotated `app-worker.log` files), causing `pg_dump` to exit with `ENOSPC` mid-stream—not a permissions regression. **Confidence: High** (reproduced in `journalctl -u nightly-backup` timestamps matching `df -h /` exhaustion; permissions on `/var/backups` are unchanged since October). **Flip condition:** Only if `pg_dump` still fails after freeing >5 GB on `/` or pointing `TMPDIR` to `/mnt/data` would a secondary failure mode exist.
