---
name: skill-factory
description: "Use when creating or updating one OpenCode skill workspace from requirements and source material."
selection:
  role: owner
  tags:
    actions:
      - create skill
      - update skill
    inputs:
      - skill requirements
      - source material
    outputs:
      - validated skill workspace
    topics:
      - OpenCode skills
    constraints:
      - direct selection profile
  use_when:
    - creating or updating one selected skill workspace under skills/<name>/
  not_for:
    - reviewing one existing skill, migrating a family, choosing taxonomy, or maintaining passive guidance
class: operation
---

# Skill Factory

Create or update one skill workspace, then pass the single post-write completion gate.

## Required Loads

- `skill-authoring-guide` — required; owns frontmatter, tags, triggers, authoring
  style, and progressive disclosure. Read its progressive-disclosure reference for the
  structure decision.
- `skill-template-library` — required single passive load; read only the exact class
  template the detailed procedure names. It grants no write, execution, delegation, or
  transitive authority.
- `markdown-writing-guide` — conditional; load it only when a canonical packet declares
  it and it loads successfully, or for direct use outside a canonical packet when prose
  is authored or substantively revised. Read
  `markdown-writing-guide -> reference/writing-quality.md` before drafting. Do not
  self-load an undeclared guide.

## Procedure

1. Read `./reference/workflow-create-update.md` in full. It is the single normative
   procedure for the profile decisions, the structure decision, the class-template copy
   test, the decision-and-claim reconciliation, blockers, the completion gate, and
   review.
2. Confirm the request is limited to one workspace under `skills/<name>/`. The factory
   writes only that workspace and never edits the template library.
3. Apply the procedure and keep its evidence: actual template source paths, declared
   substitutions or omissions, authoring check results, and the recorded completion-gate
   root, workspace, exact input, and exit. Report an open judgment item as a review
   dependency, not as completion.
4. After the last write, run the single `make -C <effective-repo-root> check-skill` gate
   recorded in the procedure. A documentation-only or migration update needs the same
   gate.
5. Perform the separate human review; gate evidence establishes only the automated
   result, not prose clarity, decision completeness, or task success.

Family migration is a workflow applied as bounded updates through this operation; each
bounded update ends with the same post-write completion gate. There is no standalone
migration operation. Taxonomy, ownership policy, review, and passive reference authority
belong to their canonical owners.

## Self-Validation

- Confirm the detailed procedure was read and its structure, copy-test, reconciliation,
  and completion-gate evidence exists.
- Confirm the structure decision names the main path, the moved material and its
  reason, a one-hop route when references exist, the hidden-mandatory-rule check, and
  the duplication check.
- Confirm the class step shape recorded in the detailed procedure holds.
- Confirm one post-write gate ran on the current workspace and recorded the effective
  root, selected workspace, exact input, and exit. A verified silent zero passes the
  automated stage only; human review remains.
- Confirm the evidence is observed, not asserted, and that a nonzero, missing,
  unknown, stale, or mismatched record blocks without an old-validator fallback.

## Docs

See `./reference/workflow-create-update.md` for the single normative procedure.
