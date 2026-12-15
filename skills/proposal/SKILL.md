---
name: proposal
description: "Use when creating an evidence-based decision proposal workspace from source documents."
selection:
  role: owner
  tags:
    actions: [create decision proposal]
    inputs: [source documents]
    outputs: [decision proposal]
    topics: [decision making, architecture]
    constraints: [source grounded]
  use_when: [source documents must become a durable decision proposal under .proposals/]
  not_for: [general assessment or executable task planning]
class: operation
---

# Proposal

Create one durable, source-preserving engineering decision proposal at `.proposals/<epoch-ms>-<slug>/PROPOSAL.md` with immutable copied sources and deterministic validation via `lint-md`.

## Normalize Input

Require a topic or summary and at least one explicit source-document path (with optional category per path; uncategorized paths default to `other`).

- Return `BLOCKED: Missing proposal topic.` when no topic or summary is supplied.
- Return `BLOCKED: Missing source documents.` when no source paths are supplied.

## Procedure

1. **Validate source paths.** Resolve every source under [Workspace Contract](reference/workspace-contract.md). Reject missing files, directories, path traversal, duplicate identities, or symlinks targeting files outside `$CWD` before creating any workspace.
2. **Check external research needs.** Consult [Research Evidence](reference/research-evidence.md) before creating the workspace:
   - If supplied sources and repository inspection already cover the decision, proceed directly without requiring a `.research/` packet.
   - If a persisted `.research/` packet (`README.md`, `answer.md`, `sources.md`, `claims.md`) is supplied, copy its files into `research/` and carry any documented unresolved gaps forward as `Evidence Gap:` items.
   - If material external evidence is missing: in interactive planning (`planner`), run `generic-research` first; in non-interactive execution, stop and report the missing evidence rather than guessing or turning missing research into an `Open Question:`.
3. **Create the workspace and copy sources unchanged.** Derive an epoch-millisecond timestamp and lowercase kebab-case slug, create `.proposals/<epoch-ms>-<slug>/` without replacing an existing directory, and copy each source byte-for-byte into its declared category directory (`analysis/`, `research/`, `design/`, `requirements/`, `notes/`, `other/`). Create only non-empty category directories.
4. **Inspect active consumers and gather facts.** Treat the supplied affected-file list as a starting point; inspect active consumers, interfaces, and tests in the repository before drafting. Resolve questions answerable by repository inspection instead of parking them as `Open Question:`.
5. **Author `PROPOSAL.md`.** Start from [the proposal template](templates/PROPOSAL.md). For direct execution, load `markdown-writing-guide` and read `markdown-writing-guide -> reference/writing-quality.md` (in canonical packet execution, use it only when already assigned and loaded). Follow:
   - [Proposal Format](reference/proposal-format.md) — exact 8-section order, proportional depth, frontmatter `status` vs. `readiness`, and `Assumption:` / `Evidence Gap:` / `Open Question:` taxonomy;
   - [Implementation Format](reference/implementation-format.md) — concrete components, interfaces, invariants, compatibility/migration, failure modes, and verification dependencies;
   - [Writing Style](reference/writing-style.md) — decision-first, high-density engineering prose without Markdown tables.
6. **Reconcile sources and validate deterministically.** Verify every copied source appears once in frontmatter `source-documents` and once as a relative link under `Sources`, remove all template placeholders and HTML comments, and run:

   ```bash
   bun ~/.config/opencode/scripts/node/src/cli/lint-md.ts "$PROPOSAL_DIR"
   ```

   Fix every violation until `lint-md` exits `0`.
7. **Review substance before returning.** Verify the recommendation, decisive constraints, credible alternatives, concrete implementation boundary, observable completion criteria, and honest uncertainty labels hold up under engineering scrutiny.

## Gotchas

- **Never touch historical workspaces:** Apply this contract only to newly created or explicitly revised proposals; leave older `.proposals/` directories byte-for-byte unchanged.
- **No Markdown tables:** `lint-md` enforces `no-tables` on `PROPOSAL.md`. Use parallel bullets or subsections for option comparisons.
- **No runbooks or numbered companions:** `PROPOSAL.md` is the sole authored file in the workspace. Describe the implementation boundary concretely for planning, not step-by-step shell procedures.
- **Keep `Evidence Gap:` and `Open Question:` distinct:** Missing external or repository facts are `Evidence Gap:` items; only genuine design trade-offs requiring a human choice are `Open Question:` items.

## Expected Output

Create `.proposals/<epoch-ms>-<slug>/PROPOSAL.md` plus declared copied-source directories, passing `lint-md` with exit `0`, and return the workspace-relative `PROPOSAL.md` path.

## References

- [Workspace Contract](reference/workspace-contract.md) — Directory layout, safe source copying, frontmatter, manifest reconciliation, and `lint-md` rules.
- [Proposal Format](reference/proposal-format.md) — Core 8-section structure, readiness states, optional domain H2s, and Questions taxonomy.
- [Implementation Format](reference/implementation-format.md) — Specifying affected components, interfaces, invariants, migration, and failure modes.
- [Research Evidence](reference/research-evidence.md) — Integrating `.research/` packets and summarizing external evidence vs. local choices.
- [Writing Style](reference/writing-style.md) — Proposal prose craft and contrastive before/after rewrites.
- [Proposal Template](templates/PROPOSAL.md) — Starting skeleton for `PROPOSAL.md`.
- [Examples](examples/README.md) — Short, standard, and complex worked proposal workspaces.
