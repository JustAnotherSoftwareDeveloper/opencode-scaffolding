---
name: adaptive-delegation
description: "Use when triaging a non-trivial user request to offload context-heavy or bounded slices to workers (or keep narrow work inline) without formal .tasks/ decomposition."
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

- **Delegate to `worker` (default for context-heavy or multi-step work)** whenever the task involves high-noise, low-retention context—external/web/docs discovery (`generic-research`), persisted analysis or audits (`generic-analysis`, `generic-audit`), ephemeral broad codebase discovery across >3 files or heavy log/test triage (`generic-executor`)—splits cleanly into 1–N vertical seams with explicit contracts and runnable checks, or is well-specified implementation suited to an isolated worker. **Single-slice offloading is still preferred whenever context isolation matters**—do not keep research, audits, or broad exploration inline solely because there is only one slice.
- **Combine both (hybrid)** when the primary agent needs to frame an ambiguous problem, apply architectural judgment, make small glue edits, or synthesize results inline while offloading noisy evidence gathering, research, audits, or isolated implementation slices to `worker`.
- **Execute inline (narrow exception)** only when the work is a direct conversational answer, a targeted lookup across 1–3 already-known files, a tiny 1–2 file edit whose briefing would cost more than the edit, or an ambiguous request that must be clarified before any slice can be briefed.

## Execution Plan

1. **Orient minimally in the repository.** Use at most a few targeted `read`, `glob`, or `grep` calls to confirm real file paths, module seams, and verification commands before deciding. Do not perform broad discovery or external research inline during orientation—offload that to a `worker` slice. If genuine ambiguity would change scope, safety, or architecture, resolve it first with `ask-question`.
2. **Select the route.** Apply the route selection criteria above to pick `delegate`, `hybrid`, or `inline`. **Default to `delegate` or `hybrid`** whenever a task will pull substantial search output, external pages, logs, or many files into context; choose `inline` only when the task clearly fits the narrow inline exception.
3. **Draft cohesive in-memory slices for delegated work.** Break delegated scope into 1–N vertical outcomes tracked in working memory or `todowrite`, keeping local tests and linters inside the slice that edits the code. When a seam boundary is non-obvious, load `task-contract` via the `skill` tool before reading `task-contract -> reference/slicing-and-granularity.md`.
4. **Assign exact worker skills per slice.** Give each delegated slice **one `class: operation` owner plus zero to three `class: documentation` skills** from exact catalog names.
   - Start from the skill names and descriptions already advertised by OpenCode's `skill` tool: operational owners own concrete execution outcomes (such as `generic-research`, `generic-analysis`, `generic-audit`, `generic-executor`, or domain `*-writer` / `*-factory` skills), while passive `documentation` skills are typically named `*-guide`, `*-library`, `*-conventions`, or `task-contract` (even when their description starts with `Use when...`), and `planning` routers explicitly identify themselves as planning references or routers.
   - Run `collect-skills` from the target workspace root whenever a skill's `class` is not unambiguous from its name and description, or when project-local `.opencode/skills/` precedence matters:

   ```sh
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   When skill ownership is ambiguous, load `task-contract` via the `skill` tool before reading `task-contract -> reference/skill-assignment.md`. Never assign `planning`, `inline`, or `delegated` skills to a worker slice.
5. **Emit the concise triage plan.** Present the route and concrete slice specifications in the format below so the caller can run inline steps directly and pass each delegated slice serially to `task-delegation`.

## Output

Produce a compact in-memory plan covering only the sections that apply:

- **Route:** `delegate`, `hybrid`, or `inline`, with a one-line justification.
- **Inline steps (if any):** Ordered actions and skills to load directly.
- **Worker slices (if any, in dependency order):** For each slice, state concrete `purpose`, `details`/non-goals, `contracts` (including predecessor handoffs), starting `filesToRead`, suggested `filesToWrite` (for persisted operations, include their artifact pattern such as `.research/<run-id>-<slug>/**`, `.analysis/<epoch-ms>-<slug>.md`, or `.audit/<epoch-ms>-<slug>.md` instead of `None`), exact `skills` (`1 operation + 0–3 documentation`), concise ordered steps, concrete `verification` (runnable commands for code/config, or artifact/citation checks for research/audits), and exact `expectedOutput` (using `None` for truly empty lists).

## Gotchas

- **Inline context-bloat trap:** Good — offload external documentation research (`generic-research`), audits (`generic-audit`), or broad codebase sweeps to a single `worker` slice so only the compressed deliverable enters the primary thread. Bad — running web searches or reading 15 files inline just because the request is a single task or feeds a later architectural decision.
- **Micro-delegation trap:** Good — fix a 10-line bug across two known files inline. Bad — spawn a `worker` for a tiny edit whose briefing costs more tokens than the change.
- **Context starvation:** Good — pass concrete symbols, file paths, contracts, and exact check commands because `worker` starts with zero chat history. Bad — delegate "fix auth like we discussed" with empty `contracts` or vague `verification`.
- **Invalid worker skill mix:** Good — `["enterprise-python-writer", "python-testing-guide"]` (1 `operation` + 1 `documentation`). Bad — assigning two `operation` skills, zero `operation` skills, or a `planning`/`inline` skill.
- **Wrong `collect-skills` project root:** Always pass `--project ~/.config/opencode/scripts/python` so discovery targets the active workspace rather than `~/.config/opencode`.

## Guardrails

- Complete triage and slicing in one pass; execution, worker dispatch, and retry loops stay in the calling primary agent and `task-delegation`.
- Keep slices in memory or `todowrite`; never write `.tasks/*.json` files here.
- Load `task-contract` via the `skill` tool before opening any `task-contract -> ...` reference; passive skills do not load transitively.
