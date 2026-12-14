---
name: <<skill-name>>
description: "Use as planning reference for <<domain>>."
selection:
  role: reference
  tags:
    actions: [explain, plan]
    inputs: [<<domain-request>>]
    outputs: [planning context]
    topics: [<<reference-subject>>]
    environments: [<<environment>>]
    constraints: [no side effects]
  use_when:
    - the request needs <<domain>> architecture, ownership, or layer context
  not_for:
    - executing or editing the planned artifact
class: planning
---

# <<Domain Planning Reference Title>>

<!-- Replace every <<...>> slot and remove this comment before running make check-skill. Passive class: no numbered steps in SKILL.md, no side effects, no Markdown tables (TABLE-001). -->

Passive planning reference for <<domain>>: ownership boundaries, structural layers, and
handoff context.

## Ownership Map

- **`<<outcome-1>>`** — Owned by `<<operation-skill-1>>`. <<One-line boundary clue.>>
- **`<<outcome-2>>`** — Owned by `<<operation-skill-2>>`. <<One-line boundary clue.>>

## Domain Context And Constraints

- <<Key architectural invariant, layer distinction, or project precedence rule.>>
- <<Explicit scope boundary (what belongs outside this domain).>>

## Reference Files

- [<<Reference Title>>](reference/<<file>>.md) — <<What it covers and when to read it.>>
