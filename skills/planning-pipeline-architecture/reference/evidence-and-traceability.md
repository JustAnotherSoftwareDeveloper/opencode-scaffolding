# Evidence and Traceability

Downstream artifacts inherit evidence from upstream artifacts by copying or citing them — never by silently editing upstream baselines or promoting assumptions into facts.

## Immutable Source Copying

- **`proposal` workspaces (`.proposals/<epoch-ms>-<slug>/`)** copy every supplied source unchanged into declared category subdirectories (`analysis/`, `research/`, `design/`, `requirements/`, `notes/`, `other/`) and reconcile them 1:1 between frontmatter `source-documents` and the `Sources` section.
- **`plan-writer` workspaces (`.plans/<epoch-ms>-<slug>/`)** copy supplied source documents (including `PROPOSAL.md` when proposal-linked) unchanged into category subdirectories alongside `tasks.json` and generated `tasks.md`.
- **Persisted `.research/` bundles** (`README.md`, `answer.md`, `sources.md`, `claims.md`) are predecessor artifacts copied into `research/` when consumed by a proposal or plan. External URLs inside `sources.md` remain bibliographic references, not copied source files.
- **Persisted `.analysis/` and `.audit/` reports** are predecessor artifacts copied unchanged into `analysis/` (or `other/` for audit reports) when they inform a proposal decision or drive a standalone remediation plan.

## Evidence and Uncertainty Labels

Keep these five prefixes consistent from `PROPOSAL.md` through `tasks.json`:

- **`Source-derived:`** Constraints, requirements, or observed facts taken from copied source documents (used in standalone and proposal-linked plans).
- **`Proposal-derived:`** Decisions, invariants, implementation targets, and verification criteria inherited from a linked `PROPOSAL.md`. Omit this label in standalone plans that have no proposal.
- **`Assumption:`** An unverified default or dependency adopted so planning stays concrete. Never restate an assumption as an established fact downstream.
- **`Evidence Gap:`** Material evidence that repository inspection or external research could not establish. State whether it blocks decision readiness or safe planning.
- **`Open Question:`** A residual engineering or scope decision requiring the user's choice, naming the viable options and consequence of deferral. Never disguise a fact you can look up in the repository as an `Open Question:`.

## Readiness Flow Into Planning

- **Standalone plans** (no `PROPOSAL.md` in sources) have no proposal readiness gate.
- **Proposal-linked plans** inspect `PROPOSAL.md`'s `status`, `readiness`, and `Questions` section before creating `.plans/`:
  - `status: accepted` or `readiness: decision-ready` (with no blocking `Evidence Gap:`) → ready for planning.
  - `not-ready`, `review-ready`, or unresolved blocking `Evidence Gap:` / `Open Question:` items → stop and confirm with the user before proceeding (or block in non-interactive execution).
