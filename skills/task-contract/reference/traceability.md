# Traceability

Keep upstream evidence, decisions, and uncertainties visibly distinguishable from inferred context so neither workers nor reviewers mistake an assumption for a settled requirement.

## Source and Proposal Labels

Use these prefixes consistently in task `context` (and `planningContext.assumptions` where packet-wide):

- **`Source-derived:`** Requirements, constraints, or observed facts inherited from supplied source documents (`analysis/`, `research/`, `requirements/`, `design/`, `notes/`, `other/`). Cite the copied relative path and section when helpful.
- **`Proposal-derived:`** Decisions, scope boundaries, invariants, implementation targets, and verification criteria inherited from a linked `PROPOSAL.md`. Use this label **only** when a `PROPOSAL.md` is actually in the source set; standalone plans use `Source-derived:`.
- **`Assumption:`** An unverified default or dependency adopted to keep planning concrete. Never silently promote an assumption into a sourced fact.
- **`Evidence Gap:`** Material evidence that repository inspection, analysis, or external research could not establish. State what is missing and whether it blocks safe execution.
- **`Open Question:`** A genuine design or scope decision that still needs the user's call (choices + trade-off or consequence of deferral). Never disguise researchable facts (such as *"which files call function X?"*) as an `Open Question:`.

## Grounding Rules

- **Cite what exists, don't invent:** Never fabricate file paths, line numbers, CLI commands, benchmarks, or test counts to make a task look thorough. Inspect the repository first; if something cannot be verified yet, record it as an `Assumption:` or `Evidence Gap:` (or split out a discovery task first).
- **Preserve copied source paths:** In `.plans/` workspaces, list the copied workspace-relative source paths in `filesToRead` whenever a task relies on those documents. Include only sources materially relevant to that task, not unrelated background dumps.
- **Preserve upstream immutability:** Copying or citing a source or `PROPOSAL.md` never authorizes modifying it. Requirements flow forward from sources → proposals → plans → `.tasks/` packets.
