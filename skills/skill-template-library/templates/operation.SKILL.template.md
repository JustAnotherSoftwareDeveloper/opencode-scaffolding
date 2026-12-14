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
    constraints: [<<safety-boundary>>]
  use_when:
    - <<positive-selection-condition>>
  not_for:
    - <<nearby-request-not-owned>>
class: operation
---

# <<Operation Title>>

<!-- Remove unused optional sections and replace every <<...>> slot before running make check-skill. No Markdown tables (TABLE-001). -->

<<One-to-two sentence statement of what this operation owns and produces.>>

## Normalize Input

Identify required inputs from the request or delegation packet:

- **`<<required-field>>`** — <<what it supplies>>.
- **`<<optional-field>>`** — <<default when omitted>>.

Return `BLOCKED: <<missing-input-reason>>` only when a required input or safety boundary
cannot be resolved from the request and repository context.

## Procedure

1. <<Inspect baseline / resolve inputs.>>
2. <<Perform core bounded work (or invoke deterministic script: `uv run --project <scripts-python-dir> <entry-point> <args>`).>>
3. <<Validate results with the strongest applicable project checks.>>

## Gotchas

- <<Non-obvious failure mode, edge case, or repo-specific trap to avoid.>>

## Self-Validation

- <<Concrete yes/no check on the produced artifact or behavior.>>
- <<Concrete yes/no check on scope and validation evidence.>>

## Expected Output

<<Artifact path/location, format, and concise report fields aligned with `~/.config/opencode/schemas/worker-result.schema.json`.>>
