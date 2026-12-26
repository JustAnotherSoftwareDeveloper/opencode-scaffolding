---
name: plan-writer
description: "Use when creating a standalone or proposal-linked source-preserving plan workspace under .plans/ or making bounded in-place corrections to an existing plan."
selection:
  role: owner
  tags:
    actions: [create source-preserving plan workspace, correct plan workspace in place]
    inputs: [topic or summary, source documents, existing plan workspace, optional PROPOSAL.md, correction request]
    outputs: [authoritative tasks.json, generated tasks.md, copied-source workspace]
    topics: [plan workspace authoring, task planning, in-place correction]
    constraints: [source preserving, standalone or proposal-linked, schema-aligned]
  use_when:
    - source documents or an accepted proposal must become a durable, editable plan under .plans/
    - an existing plan under .plans/ needs bounded in-place corrections to tasks.json and tasks.md
  not_for: [authoring a decision proposal, executing a plan directly, publishing a .tasks/ execution packet]
class: operation
---

# Plan Writer

Author durable, source-preserving task plans at `.plans/<epoch-ms>-<slug>/` with immutable copied sources, authoritative `tasks.json` conforming to `~/.config/opencode/schemas/task-packet.schema.json`, and generated `tasks.md`. Also handle bounded in-place corrections to existing plan workspaces.

A `.plans/` workspace is a reviewable planning artifact, not an execution trigger; execution still runs through `orchestrator` → `decomposer` (`breakdown-tasks`) → `.tasks/`.

## Normalize Input

- **Create Plan:** Require a topic or summary and at least one explicit source-document path (optional category per path; default `other`). Block if either is missing. When `PROPOSAL.md` is included, check its `status`, `readiness`, and `Questions` per [Workspace Contract](reference/workspace-contract.md); standalone plans have no proposal gate.
- **In-Place Correction:** Require an existing `$PLAN_DIR` with readable `tasks.json` plus a correction request (direct edits, finding IDs, or an optional audit report). No audit report or proposal baseline is required as a precondition.

## Create Plan

1. **Validate and copy sources.** Follow [Workspace Contract](reference/workspace-contract.md). Verify every source path resolves to a regular file inside `$CWD`, check proposal readiness when `PROPOSAL.md` is present, create `.plans/<epoch-ms>-<slug>/` without replacing an existing directory, and copy sources byte-for-byte into declared category subdirectories (`analysis/`, `research/`, `requirements/`, `design/`, `notes/`, `other/`).
2. **Collect planning and documentation skills, then load shared semantics.** Run from the workspace root:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class planning
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   Block on non-zero exit.
   - Load `task-contract` via the `skill` tool (reconciled against the `documentation` collector result; in canonical worker execution, use it when already declared and loaded) and consult `task-contract -> reference/slicing-and-granularity.md`, `task-contract -> reference/contracts-and-handoffs.md`, `task-contract -> reference/skill-assignment.md`, and `task-contract -> reference/traceability.md`.
   - Select every materially relevant `class: planning` skill and load each via the `skill` tool; record their names in `planningContext.planningSkills`.
   - For substantive prose authoring in direct workflows, load `markdown-writing-guide` and read `markdown-writing-guide -> reference/writing-quality.md` (in canonical worker execution, use it only when already declared and loaded).
3. **Inspect the repository and copied sources.** Use `read`, `glob`, and `grep` to ground file paths, module boundaries, existing tests, and runnable verification commands against real repository state before slicing.
4. **Author cohesive task slices (without `skills[]`).** Follow `task-contract` and [Task Authoring](reference/task-authoring.md) to draft the canonical packet root (`summary`, author-selected kebab-case `slug`, `planningContext`, and ordered `tasks[]` with `contracts`, `filesToRead`, `filesToWrite`, `executionInstructions`, `verification`, `expectedOutput`, and `dependencies`). Keep copied workspace-relative source paths in `filesToRead` where material, and label inherited requirements `Proposal-derived:` (when linked to `PROPOSAL.md`) or `Source-derived:`.
5. **Collect operation skills and assign `skills[]`.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   ```

   Block on non-zero exit. Using the `operation` output and the `documentation` output from step 2, apply `task-contract -> reference/skill-assignment.md` to assign each task exactly one `class: operation` owner plus zero to three `class: documentation` skills. Inspect a candidate's `SKILL.md` only when collector metadata is insufficient to confirm fit; do not load every assigned documentation skill during planning.
6. **Publish `tasks.json` atomically and validate.** Follow [Scripts](reference/scripts.md): write the draft to a temp file, publish to `$PLAN_DIR/tasks.json` via `init-task-packet --output-file`, remove the temp draft, and run `validate-task-structure --state-file "$PLAN_DIR/tasks.json" --schema ~/.config/opencode/schemas/task-packet.schema.json --auto-fix` until exit `0` without `"fixed": true`.
7. **Render `tasks.md` and sanity-check.** Run `render-task-markdown --input "$PLAN_DIR/tasks.json" --output "$PLAN_DIR/tasks.md"` (without `--overwrite`). Confirm every task `taskId`, `purpose`, and `dependencies` edge in `tasks.md` matches `tasks.json` in order and all copied sources remain intact.

## In-Place Correction

Follow [Correction Workflow](reference/correction-workflow.md) for bounded edits to an existing `$PLAN_DIR`:

1. Confirm `$PLAN_DIR/tasks.json` is readable and identify the exact requested edits or finding IDs.
2. Edit only the authorized fields in `$PLAN_DIR/tasks.json`, preserving unrelated tasks, packet `slug`, source traceability, and untouched copied sources or upstream proposals.
3. Run `validate-task-structure` **without** `--auto-fix` (see [Scripts](reference/scripts.md)); fix only scoped violations and block if validation demands out-of-scope changes.
4. Regenerate `$PLAN_DIR/tasks.md` via `render-task-markdown --overwrite` (never hand-edit `tasks.md`).
5. Confirm `tasks.md` matches `tasks.json` and no copied source or upstream proposal changed.

## Gotchas

- **Run CLIs from the workspace root:** Always invoke `uv run --project ~/.config/opencode/scripts/python ...` from the target repository root so relative paths resolve cleanly.
- **`tasks.json` is the single source of truth:** Never hand-edit `tasks.md`; edit `tasks.json`, validate, then regenerate `tasks.md`.
- **No audit prerequisite:** Neither initial publication nor ordinary correction requires a `plan-audit` or re-audit.
- **Fail closed:** Never hide collector or validation failures behind `generic-executor`, and never modify original or copied source documents.

## References

- [Workspace Contract](reference/workspace-contract.md) — `.plans/` layout, source copying, proposal readiness check, and `tasks.md` projection rules.
- [Task Authoring](reference/task-authoring.md) — Translating proposals and source documents into grounded, worker-ready task fields.
- [Correction Workflow](reference/correction-workflow.md) — Bounded in-place edits from user requests or `plan-audit` finding IDs.
- [Scripts](reference/scripts.md) — Exact CLI commands for publication, validation, and rendering.
