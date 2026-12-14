---
name: <<skill-name>>
description: "Use when referencing <<domain-context>>."
selection:
  role: reference
  tags:
    actions: [reference, explain]
    inputs: [<<source-material>>]
    outputs: [reference context]
    topics: [<<reference-subject>>]
    environments: [<<environment>>]
    constraints: [passive, no side effects]
  use_when:
    - the request needs <<domain-context>> reference material
  not_for:
    - executing a workflow or editing the referenced artifact
class: documentation
---

# <<Shared Reference Title>>

<!-- Replace every <<...>> slot and remove this comment before running make check-skill. Passive class: no numbered steps in SKILL.md, no side effects, no Markdown tables (TABLE-001). -->

Passive reference store for <<domain-context>>. Load only the supporting files relevant
to your current task.

## Documentation Files

- [<<File 1 Title>>](reference/<<file-1>>.md) — <<What it answers and when to read it.>>
- [<<File 2 Title>>](reference/<<file-2>>.md) — <<What it answers and when to read it.>>

## Scope And Precedence

- <<Target version/runtime scope and precedence (e.g., existing project config first).>>
- <<What stays outside this reference and which skill owns it.>>
