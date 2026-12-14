---
name: <<skill-name>>
description: "Use when <<trigger-condition>>."
selection:
  role: owner
  tags:
    actions: [<<owned-action>>]
    inputs: [<<input>>]
    outputs: [<<output>>]
    topics: [<<topic>>]
    environments: [<<environment>>]
    constraints: [single pass]
  use_when:
    - <<positive-selection-condition>>
  not_for:
    - <<nearby-request-not-owned>>
class: inline
---

# <<Single-Pass Workflow Title>>

<!-- Replace every <<...>> slot and remove this comment before running make check-skill. No Markdown tables (TABLE-001). -->

<<One-sentence summary of what this single-pass skill produces directly for the caller.>>

## Input

- **`<<field>>`** — <<expected input or context>>.

## Execution Plan

1. <<Normalize input and inspect required local context.>>
2. <<Perform single-pass reasoning or deterministic script call (`uv run --project <scripts-python-dir> <entry-point> <args>`).>>
3. <<Emit output in the format below without looping or sub-delegating.>>

## Output

<<Exact output structure, destination (if any), and completeness criteria.>>

```text
<<Optional compact output example>>
```

## Guardrails

- <<Key scope or safety boundary.>>
