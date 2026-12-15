# Research Bundle Contract

Persist every completed research run as a durable four-file bundle under repository-root `.research/<run-id>-<slug>/`. Keep all four filenames exact so downstream readers and workflows can consume the bundle predictably.

## Path And Collision Rules

- **Location:** `<repo-root>/.research/<run-id>-<slug>/` (create `.research/` if absent; if no git repository root exists, use `$CWD/.research/`).
- **Run ID:** Use a unique lowercase ASCII identifier, defaulting to current Unix epoch milliseconds (for example, `1765804920123`).
- **Slug:** Derive a concise lowercase kebab-case slug from the research question (`a-z`, `0-9`, single `-` separators, trimmed). Reject path separators (`/` or `..`) if a caller supplies an explicit slug.
- **No overwrite:** Check whether the target bundle directory already exists before writing. If it exists, pick a fresh run ID rather than overwriting or merging into an existing bundle.
- **No repo side effects:** Do not edit `.gitignore`, git tracking config, or prior `.research/` runs.

## Required Four-File Structure

Use stable IDs across the bundle: `A1`, `A2`, ... for search attempts; `S1`, `S2`, ... for inspected sources; `C1`, `C2`, ... for material claims.

### `README.md`

Lightweight manifest linking the bundle together:

- **Question:** Normalized research question.
- **Intended Use:** Why the caller needs this evidence (or `Not specified`).
- **Scope And Time Boundary:** Target versions, OS/domain boundaries, and cutoff date or `Current as of <YYYY-MM-DD>`.
- **Created At:** Observed UTC timestamp (or `unavailable`).
- **Bundle Status:** `complete` (only after all four files and cross-IDs are verified) or `incomplete` (with reason).
- **Files:** Relative links to `./answer.md`, `./sources.md`, and `./claims.md`.

### `answer.md`

The primary reader-facing document:

- **Question:** Normalized question.
- **Scope:** Boundaries, target versions/platforms, and explicit exclusions.
- **Answer / Findings:** Direct answer up front, followed by sub-question sections with inline claim citations (`[C1]`, `[C2]`).
- **Interpretation:** Researcher synthesis or cross-source inferences clearly separated from direct source reports.
- **Disagreements, Uncertainty, And Limitations:** Conflicting sources, version/environment caveats, inaccessible sources, and unresolved evidence gaps.

### `sources.md`

Two clearly separated sections:

- **Search Log:** One entry per meaningful search/lookup attempt (`A1`, `A2`, ...) recording tool invoked, exact query/target, purpose, outcome, and visible result count (if surfaced).
- **Inspected Sources:** One entry per used source (`S1`, `S2`, ...) recording title, URL (or local command/doc path), discovery tool, page-reading tool, inspected section/passage location, and publication date/author/version (or `unavailable` when not surfaced). Note any candidate URLs that failed to fetch and were not relied on.

### `claims.md`

One entry per material claim (`C1`, `C2`, ...) recording:

- **Claim:** Concise, testable statement.
- **Type:** `source-reported` or `interpretation`.
- **Supporting Sources:** `S*` IDs with exact inspected section/passage references.
- **Qualifying Or Contrary Evidence:** `S*` IDs and passages that limit or contradict the claim (or `None observed`).
- **Appraisal Notes:** Brief task-relative fit note (authority, version match, freshness, or limitation).

## Worked Example (Good Vs. Shallow Claim Entry)

**Shallow (avoid):**

```markdown
- **C1:** `systemd` restarts failed services automatically. (Source: S1 blog post)
```

**Traceable and qualified (preferred):**

```markdown
### C1
- **Claim:** `systemd` does not restart a service on failure unless `Restart=` is explicitly configured; the default is `Restart=no`.
- **Type:** source-reported
- **Supporting Sources:** `S1` (`systemd.service(5)`, section "Options -> Restart=" — states `no` is the default and lists exit-cause triggers for `on-failure` vs `always`).
- **Qualifying Or Contrary Evidence:** None observed. Note that unit-specific vendor packages often ship `Restart=on-failure` in `/usr/lib/systemd/system/*.service`, which overrides the daemon default (`S2`, Debian packaging policy note).
- **Appraisal Notes:** Primary upstream manual (`S1`, systemd v255); directly governs default Linux unit behavior.
```

## Pre-Completion Verification

Before marking `Bundle Status: complete` in `README.md`:

1. Confirm all four files exist inside the new bundle directory and are non-empty.
2. Confirm every `[C*]` referenced in `answer.md` exists in `claims.md`.
3. Confirm every `S*` referenced in `claims.md` resolves to an inspected entry in `sources.md` (not a failed/uninspected fetch).
4. Confirm `answer.md` and `claims.md` agree on caveats, disagreements, and gaps.
