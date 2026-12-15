# Proposal Workspace Contract

## Directory Layout

```text
.proposals/<epoch-ms>-<slug>/
  PROPOSAL.md
  <category>/
    <copied-source-file>
```

- `<epoch-ms>` is a 13-digit Unix epoch-millisecond timestamp; `<slug>` is lowercase ASCII kebab-case. Never overwrite an existing proposal directory.
- `PROPOSAL.md` is the sole authored document in the workspace root. Do not create legacy numbered files (`01-*.md`, `10-implementation.md`, `11-supporting-sources.md`, `implementation.md`, `INDEX.md`, `metadata.md`) or separate companion summaries.
- Allowed source categories: `analysis`, `research`, `requirements`, `design`, `notes`, and `other`. Create a category directory only when it contains copied files. Predecessor `.analysis/` reports belong in `analysis/`, `.research/` bundle files belong in `research/`, and `.audit/` reports belong in `analysis/` or `other/`.

## Safe Source Copying

- Resolve every supplied source path from `$CWD` and confirm it is a regular file inside `$CWD` before creating the workspace.
- Reject missing paths, directories, devices/sockets, `..` traversal, duplicate source identities, and symlinks whose resolved target escapes `$CWD`. If a safe symlink resolves to a regular file inside `$CWD`, copy its contents as a regular file.
- Copy source files byte-for-byte without modifying them or the originals. Preserve filenames unless a deterministic collision suffix (e.g., `-2`) is needed.

## Frontmatter

Every `PROPOSAL.md` begins with valid YAML frontmatter containing these seven required fields:

- `title` — Human-readable proposal title.
- `slug` — Lowercase kebab-case slug matching the workspace directory.
- `created` — Epoch-millisecond timestamp string.
- `created-at` — UTC ISO-8601 timestamp (e.g., `2026-12-14T18:00:00Z`).
- `status` — Lifecycle state: `draft` (default for new proposals), `accepted`, `rejected`, or `superseded`.
- `readiness` — Evidence and decision closure:
  - `not-ready` — Recommendation, evidence, or implementation boundary is still incomplete or blocked by unresolved questions/gaps.
  - `review-ready` — Coherent and reviewable; residual `Open Question:` items are resolved, though non-blocking or tracked evidence gaps may still need review.
  - `decision-ready` — No unresolved blocking `Evidence Gap:` or blocking `Open Question:` remains; ready to accept or plan from.
- `source-documents` — Non-empty YAML list of safe workspace-relative paths for every copied source file.

Keep `status` and `readiness` independent: reaching `decision-ready` records evidence closure, not automatic acceptance or execution.

## Source Manifest Reconciliation

Frontmatter `source-documents`, the copied regular files on disk, and internal relative links under `## Sources` must match 1:1:

- Every `source-documents` entry must be a safe relative path resolving to a copied regular file inside the workspace, and appear **exactly once** as an internal Markdown link under `## Sources`.
- Every internal link under `## Sources` must appear in `source-documents` with no duplicates.
- External URLs (bibliographic references, upstream docs) may appear under `## Sources` without being listed in `source-documents`.

## Validation Command (`lint-md`)

Run the workspace validator after writing or revising `PROPOSAL.md`:

```bash
bun ~/.config/opencode/scripts/node/src/cli/lint-md.ts "$PROPOSAL_DIR"
```

`lint-md` checks frontmatter validity and required fields, exact H2 order and uniqueness, TOC completeness/order/anchors (no self-link), 1:1 `source-documents` ↔ `Sources` reconciliation, broken or escaping relative links, leftover `{{...}}` placeholders or HTML comments, legacy root artifacts, and `no-tables`. Passing `lint-md` confirms structural conformance only; review technical accuracy, completeness, and trade-offs separately.
