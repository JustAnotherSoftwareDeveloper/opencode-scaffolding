---
name: adaptive-delegation
description: "Use when triaging a user request into direct inline execution or bounded worker slices without formal .tasks/ decomposition."
selection:
  role: owner
  tags:
    actions: [triage request, slice tasks informally]
    inputs: [user request, repository context]
    outputs: [inline or worker execution plan]
    topics: [delegation triage, inline versus worker routing, informal task slicing]
    constraints: [single pass, no .tasks/ files]
  use_when:
    - a primary agent must decide whether to execute work inline or delegate bounded slices without .tasks/ files
  not_for:
    - formal .tasks/ decomposition (use breakdown-tasks or dispatch-decompose)
    - dispatching one worker packet and validating its report (use task-delegation)
    - authoring durable .plans/ workspaces (use plan-writer)
    - executing domain implementation, research, or audit work directly
class: inline
---

# Triage Requests For Inline Or Worker Execution

Single-pass checklist for deciding whether a primary agent should execute a request inline, delegate bounded slices to `worker`, or combine both without formal `.tasks/` decomposition.

## Input

- **User request** — The active goal, constraints, and any referenced paths or prior-turn decisions.
- **Repository context** — Concrete files, conventions, and verification commands observed before slicing.

## Route Selection Criteria

- **Execute inline** when the work touches 1–3 known files or a quick fix, depends on verbatim snippets or ongoing conversational judgment, remains ambiguous until clarified, or requires the primary model's architectural reasoning.
- **Delegate to `worker`** when the work is high-noise and low-retention (broad codebase exploration, heavy log or test triage, standalone research or audits where only the compressed deliverable matters), splits cleanly into 1–N vertical seams with explicit contracts and runnable checks, or is well-specified implementation suited to an isolated worker model.
- **Combine both (hybrid)** when the primary agent handles tight-coupled framing, small glue edits, or final synthesis inline while delegating one or more isolated, self-contained slices to `worker`.

## Execution Plan

1. **Orient minimally in the repository.** Use `read`, `glob`, and `grep` to confirm real file paths, module seams, and runnable verification commands before deciding. If genuine ambiguity would change scope, safety, or architecture, resolve it first with `ask-question`.
2. **Select the route.** Apply the route selection criteria above to pick `inline`, `delegate`, or `hybrid`. Default to `inline` when delegation overhead outweighs context isolation or specialization gains.
3. **Draft cohesive in-memory slices for delegated work.** Break delegated scope into 1–N vertical outcomes tracked in working memory or `todowrite`, keeping local tests and linters inside the slice that edits the code. When a seam boundary is non-obvious, load `task-contract` via the `skill` tool before reading `task-contract -> reference/slicing-and-granularity.md`.
4. **Assign exact worker skills per slice.** Give each delegated slice **one `class: operation` owner plus zero to two `class: documentation` skills** from exact catalog names. Run `collect-skills` from the target workspace root when uncertain of exact names or classes:

   ```sh
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   When skill ownership is ambiguous, load `task-contract` via the `skill` tool before reading `task-contract -> reference/skill-assignment.md`. Never assign `planning`, `inline`, or `delegated` skills to a worker slice.
5. **Emit the concise triage plan.** Present the route and concrete slice specifications in the format below so the caller can run inline steps directly and pass each delegated slice serially to `task-delegation`.

## Output

Produce a compact in-memory plan covering only the sections that apply:

- **Route:** `inline`, `delegate`, or `hybrid`, with a one-line justification.
- **Inline steps (if any):** Ordered actions and skills to load directly.
- **Worker slices (if any, in dependency order):** For each slice, state concrete `purpose`, `details`/non-goals, `contracts` (including predecessor handoffs), starting `filesToRead`, suggested `filesToWrite`, exact `skills` (`1 operation + 0–2 documentation`), concise ordered steps, runnable `verification`, and exact `expectedOutput` (using `None` for empty lists).

## Gotchas

- **Micro-delegation trap:** Good — fix a 10-line bug across two known files inline. Bad — spawn a `worker` for a tiny edit whose briefing costs more tokens than the change.
- **Context starvation:** Good — pass concrete symbols, file paths, contracts, and exact check commands because `worker` starts with zero chat history. Bad — delegate "fix auth like we discussed" with empty `contracts` or vague `verification`.
- **Invalid worker skill mix:** Good — `["enterprise-python-writer", "python-testing-guide"]` (1 `operation` + 1 `documentation`). Bad — assigning two `operation` skills, zero `operation` skills, or a `planning`/`inline` skill.
- **Wrong `collect-skills` project root:** Always pass `--project ~/.config/opencode/scripts/python` so discovery targets the active workspace rather than `~/.config/opencode`.

## Guardrails

- Complete triage and slicing in one pass; execution, worker dispatch, and retry loops stay in the calling primary agent and `task-delegation`.
- Keep slices in memory or `todowrite`; never write `.tasks/*.json` files here.
- Load `task-contract` via the `skill` tool before opening any `task-contract -> ...` reference; passive skills do not load transitively.
