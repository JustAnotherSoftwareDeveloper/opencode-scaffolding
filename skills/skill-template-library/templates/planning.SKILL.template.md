---
name: <<skill-name>>
description: "Use as planning reference for <<domain>>."
selection:
  role: reference
  tags:
    actions: [explain, plan]
    inputs: [<<domain request>>]
    outputs: [planning context]
    topics: [<<reference-subject>>]
    environments: [<<environment>>]
    constraints: [no side effects]
  aliases: [<<alias>>] # optional recognition-only wording
  use_when: [the request needs <<domain>> planning context]
  not_for: [executing or editing the planned artifact]
class: planning
---

# Domain Planning Reference

This skill owns passive <<domain>> planning context and supplies it on request; it
performs no procedure, tool use, side effects, or execution steps.

`aliases` is optional recognition-only metadata. Use it only for alternate wording
that should resolve to this skill's canonical `name`; it must not create another
skill, change ownership or class, or authorize routing, delegation, or loading.

> **Normative scaffold (template-only note; remove after instantiation):** This file is
> the normative planning-class scaffold for a new workspace. Copy it and substitute
> every declared placeholder. Blocks marked **Illustrative** are examples only and are
> not normative substitution content.

> **Editorial constraint:** Do not use Markdown tables when filling this template. Use bullet lists, definition lists, or subsection headings for structured data.

Replace all `<<placeholder>>` items below.
This template captures planning context for a single domain.
It is a **reference context**, not a procedure runner.
Planning skills must not produce side effects, modify files, invoke tools, or define execution steps.

## Domain Context

<<Capture structural knowledge about the domain: API architecture, testing setup, code architecture, data flow, deployment topology. Use 2-5 bullet points or short paragraphs.>>

## Key Considerations

<<Capture domain-specific constraints, assumptions, trade-offs, non-goals, and known limitations. Use 2-5 bullet points.>>
`<<Explain what the domain boundary does not include and why.>>`

## Common Workflows

Create a workflow file from the common-workflow template for each common planning
workflow in this domain. Then list each below using this format: name - optional skill -
description:

When the workflow involves deterministic processing, note the Python script that handles it:
`scripts/python/<entry-point>`.

- `<<workflow-name>>` - `<<optional skill>>` - `<<quick description>>`
- `<<workflow-name>>` - `<<optional skill>>` - `<<quick description>>`
- `<<workflow-name>>` - `<<optional skill>>` - `<<quick description>>`

## Related Skills

- `<<skill-name>>`: `<<one-sentence description of when to use this skill>>`
- `<<skill-name>>`: `<<one-sentence description of when to use this skill>>`
This is for quick reference during planning.

## Self-Validation

- [ ] No Markdown tables in filled content (use bullet lists instead).

## Cross-References

- `./common-workflow.md` — Workflow file template used by the Common Workflows section.
- Load `skill-template-library` for the canonical template set and its documentation.

## Docs

See the [Common Workflows](#common-workflows) section for workflow definitions.
Base directory for this skill: `file:///<<path-to-skill-directory>>`

> **Optional history and fixture section (template-only note; remove after
> instantiation):** A completed workspace may add `## History and Fixture Notes` as its
> final section to record history, version snapshots, or fixture notes. The section is
> optional: do not add an empty section just to satisfy this convention. It must not
> contain operative instructions.
