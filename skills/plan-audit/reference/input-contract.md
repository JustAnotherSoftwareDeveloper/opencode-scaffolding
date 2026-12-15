# Plan Audit Input Contract

## Required and Optional Inputs

- **`planDir` (required):** Path to an existing `.plans/<epoch-ms>-<slug>/` workspace inside the repository root containing `tasks.json`, optional `tasks.md`, and copied sources.
- **`proposalDir` (required):** Path to the authoritative `.proposals/<epoch-ms>-<slug>/` baseline containing a regular `PROPOSAL.md` file (valid YAML frontmatter, canonical 8 H2 sections, and every file listed in `source-documents`).
- **`auditOutput` (optional):** Destination Markdown file path under repository-root `.audit/`. When omitted, default to `.audit/<epoch-ms>-<plan-slug>.md`.

## Output and Read-Only Boundaries

- `auditOutput` must resolve strictly beneath `<repo-root>/.audit/`, outside `planDir`, `proposalDir`, and any skill directory.
- Auto-create `<repo-root>/.audit/` when absent.
- Never overwrite an existing report file; block if `auditOutput` already exists.
- The audit report is the **only** file written. Never create, edit, or delete files inside `planDir`, `proposalDir`, or copied source directories.

## Snapshot Integrity and Drift Detection

1. Before running checks, `scripts/plan_audit.py` computes a sorted SHA-256 manifest (`label`, relative `path`, `bytes`, `sha256`) covering every regular file in `planDir` and `proposalDir`.
2. Immediately before emitting results, the verifier recomputes the manifest and compares both snapshots byte-for-byte.
3. Any added, removed, or modified file during the audit emits a `BLOCKED` integrity finding (`INT-INPUT-DRIFT`) and marks affected checks `BLOCKED`.
