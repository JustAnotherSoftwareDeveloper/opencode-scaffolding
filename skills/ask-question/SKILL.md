---
name: ask-question
description: "Use when unresolved ambiguity would materially change execution and a single batched question call can resolve it."
selection:
  role: owner
  tags:
    actions: [clarify]
    inputs: [ambiguous request, unverified assumptions]
    outputs: [clarifying user answers]
    constraints: [material ambiguity]
  use_when: [an unanswered decision would materially change the next execution step]
  not_for: [requests already answered by the prompt or repository evidence]
class: inline
---

# Ask Clarifying Questions

Reloadable checklist for resolving genuine ambiguity through OpenCode's native `question` tool before execution proceeds.

## When To Skip

If every necessary detail is already specified or safely resolvable from repository evidence, **do not call the `question` tool** — proceed directly to the next step. Never invent confirmation or preference questions, and never call `question` with an empty `questions` array.

## Execution Steps

1. Identify only the concrete unresolved decisions (1 to 5 max) whose answers would materially change scope, safety, authority, or output.
2. Formulate one focused question per decision point:
   - **`header`:** short UI badge label (concise, ideally 12 characters or fewer, max 30).
   - **`question`:** one clear sentence naming the concrete decision.
   - **`options`:** 2 to 4 distinct `{label, description}` choices. Put the recommended choice first with `(Recommended)` when a sensible default exists. Do **not** add a manual "Other" option — OpenCode provides free-text custom input natively.
   - **`multiple`:** set `true` only when choices are not mutually exclusive; otherwise `false`.
3. Invoke the `question` tool **once** with all 1 to 5 questions in a single batch. Avoid multi-round interrogation.
4. Carry the user's returned answers verbatim into the next orchestration step (re-decomposition, plan display, or worker dispatch) without filtering or overriding them.

## Guardrails

- Ask only when the answer changes execution; do not re-ask what the prompt or repository already answers.
- Keep each question scoped to one decision point (purpose, scope, constraint, or preference).
- Never submit an empty `questions` array to the `question` tool.
