---
name: skill-template-library
description: "Use when selecting canonical class templates, schema pointers, or script-invocation snippets while creating or reshaping an OpenCode skill."
selection:
  role: reference
  tags:
    actions: [reference, scaffold, select]
    inputs: [skill requirements, source material]
    outputs: [skill scaffold]
    topics: [skill templates, script snippets]
    environments: [OpenCode]
    constraints: [documentation-only]
  use_when: [an author needs a class-specific SKILL.md template or script snippet]
  not_for: [executing a skill workflow, maintaining an existing skill, assigning task skills]
  supports: [skill-factory]
class: documentation
---

# Skill Template Library

Passive store of copy-ready class templates, schema pointers, and script snippets.
Replace every `<<...>>` placeholder and remove template-only notes when instantiating.
For frontmatter, tagging, style, and disclosure rules, load `skill-authoring-guide` and
read `skill-authoring-guide -> reference/frontmatter-rules.md`.

## Class Templates

- [Operation template](templates/operation.SKILL.template.md) — Bounded, self-validating
  procedure (default active class).
- [Delegated template](templates/delegated.SKILL.template.md) — Subtask receiver
  invoked via an 8-section delegation packet.
- [Inline template](templates/inline.SKILL.template.md) — Single-pass reasoning skill
  for a primary agent.
- [Planning template](templates/planning.SKILL.template.md) — Passive structural and
  ownership context.
- [Documentation template](templates/documentation.SKILL.template.md) — Passive shared
  reference store.
- [Common workflow template](templates/common-workflow.md) — Passive reference workflow
  document.

## Schemas And Snippets

- [Schema Index](schemas/index.md) — Pointer to the canonical metadata JSON Schema and
  required frontmatter shape.
- [Snippets Index](snippets/index.md) — Reusable Python, Node/Bun, and Shell script
  invocation snippets.
