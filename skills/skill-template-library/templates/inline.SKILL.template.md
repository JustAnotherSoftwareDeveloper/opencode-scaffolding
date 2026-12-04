---
name: <<skill-name>>
description: "Use when <<trigger condition>>."
selection:
  role: owner
  tags:
    actions: [<<owned-action>>]
    inputs: [<<input>>]
    outputs: [<<output>>]
    topics: [<<topic>>]
    environments: [<<environment>>]
    constraints: [single pass]
  aliases: [<<alias>>] # optional recognition-only wording
  use_when: [<<positive selection condition>>]
  not_for: [<<nearby request not owned>>]
class: inline
---

# Single-Pass Skill Workflow

This skill's purpose is to <<owned-action>> in a single pass, and it owns the bounded
result; it does not delegate or loop.

`aliases` is optional recognition-only metadata. Use it only for alternate wording
that should resolve to this skill's canonical `name`; it must not create another
skill, change ownership or class, or authorize routing, delegation, or loading.

> **Normative scaffold (template-only note; remove after instantiation):** This file is
> the normative inline-class scaffold for a new workspace. Copy it and substitute every
> declared placeholder. Blocks marked **Illustrative** are examples only and are not
> normative substitution content.

> **Editorial constraint:** Do not use Markdown tables when filling this template. Use bullet lists, definition lists, or subsection headings for structured data.

One-line summary of what this inline skill accomplishes in a single pass.

## Input

Free-form prompt or structured input expected by this skill.

- **`<<field>>`**: `<<description>>`
- **`<<field>>`**: `<<description>>`

## Output

Concrete description of what this skill produces and in what format.

### Output Format

<<Format description with inline code, bullet lists, or schema references as appropriate.>>

**Illustrative:** the fenced block below shows an output shape to adapt; it is not
normative substitution content.

```text
<<template or example of output>>
```

<<Optional: Additional domain-specific section between Output and Execution Plan.>>

## Execution Plan

1. <<Step 1>> — see [Input](#input).
2. When a step involves deterministic data processing, delegate that processing to a script:
   Load `skill-architect` to resolve script paths using the global/project-local resolution order.
   - **Command slots:** Resolve `<scripts-python-dir>` and `<scripts-node-dir>` using the `skill-architect` path-resolution rules above. Take `<entry-point>` from the selected script's concrete entry point and `<args>` from its declared CLI inputs. Substitute these single-angle slots with their concrete values when instantiating the skill. `[args]` remains optional-argument notation.
   - **Python script:** `uv run --project <scripts-python-dir> <entry-point> <args>`
   - **Node script:** `bun run --cwd <scripts-node-dir> <entry-point> [args]`
   Incorporate the script's output into the reasoning context.
3. <<Step 2>> — see [Output Format](#output-format).
4. <<Step 3>> — produce output per [Output](#output).

This is a single-pass process.
Do not loop or perform multi-phase orchestration.

## Guardrails

- <<guardrail 1>>
- <<guardrail 2>>
- <<guardrail 3>>

## Cross-References

- Load `skill-architect` for path resolution rules for script invocations within this skill.

## Self-Validation

- Name matches directory name.
- Description starts with "Use when".
- Class is `inline`.
- Selection role is `owner` and all used tag groups contain concrete values.
- All `<<placeholders>>` are replaced.
- No remaining old-template sections.
- [ ] No Markdown tables in filled content (use bullet lists instead).

## Docs

See the [Skill Template Library](./) for the canonical template set and its documentation.

> **Optional history and fixture section (template-only note; remove after
> instantiation):** A completed workspace may add `## History and Fixture Notes` as its
> final section to record history, version snapshots, or fixture notes. The section is
> optional: do not add an empty section just to satisfy this convention. It must not
> contain operative instructions.
