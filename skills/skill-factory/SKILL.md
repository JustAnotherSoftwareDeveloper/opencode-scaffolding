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
    - reviewing one existing skill, choosing taxonomy, or editing skill-template-library
class: operation
---

# Skill Factory

Create or update one skill workspace under `skills/<name>/`, then pass the single
post-write completion gate.

## Required Loads

- `skill-authoring-guide` — required; owns frontmatter, tags, triggers, authoring
  style, progressive disclosure, cross-references, and maintenance rules.
- `skill-template-library` — required when creating a new skill (or reshaping an
  existing one); read only the exact class template named in the procedure.
- `markdown-writing-guide` — conditional; load it in direct use when authoring or
  revising prose, or use it in a canonical packet only when declared and already loaded.
  Read `markdown-writing-guide -> reference/writing-quality.md` before drafting.

## Procedure

1. Read `./reference/workflow-create-update.md` for the full step-by-step workflow,
   blockers, and gate command.
2. Confirm the request targets one workspace under `skills/<name>/` and does not edit
   `skill-template-library`.
3. Draft or update the skill using the authoring-style, progressive-disclosure, and
   worker-compatibility rules from `skill-authoring-guide`.
4. After the last write, run the single `make -C <effective-repo-root> check-skill` gate
   recorded in the procedure. A documentation-only or migration update needs the same
   gate.
5. Perform a separate human or effectiveness review of clarity, token economy, trigger
   discrimination, and worker compatibility.

## Self-Validation

- The target workspace is a single skill under `skills/<name>/` and no template-library
  file was modified.
- `SKILL.md` stays lean, matches its class step shape, avoids baseline-knowledge
  lecturing and worker-blocking traps, and contains no live Markdown tables.
- One post-write `check-skill` run completed on the final workspace with an observed
  exit 0 and recorded command input.

## Docs

See [Create And Update Workflow](./reference/workflow-create-update.md) for the full
procedure and named blockers.
