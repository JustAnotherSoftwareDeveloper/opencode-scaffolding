---
name: breakdown-tasks
description: "Use when decomposing a user request into cohesive, verifiable task packets grounded in planning skills and repository evidence."
selection:
  role: owner
  tags:
    actions: [decompose, plan breakdown]
    inputs: [user request, correction diagnosis, optional plan workspace]
    outputs: [canonical task packet JSON]
    topics: [task decomposition, slicing, skill assignment]
    constraints: [cohesive verifiable slices, planning-skill guided]
  use_when: [a request must be decomposed into worker-ready tasks under .tasks/]
  not_for: [executing an existing task packet, authoring a .plans/ workspace]
class: delegated
---

# Decompose Requests Into Worker-Ready Task Packets

Turn a user request (and any referenced files, clarifications, or correction feedback) into a canonical, repository-grounded `.tasks/<timestamp>-<slug>.json` packet conforming to `~/.config/opencode/schemas/task-packet.schema.json`.

## Input Contract

Read and normalize `REQUEST` (or `PURPOSE` and `DETAILS`), `REFERENCED FILES`, any `CLARIFICATIONS`, and any `CORRECTION FEEDBACK`, preserving scope, constraints, source files, and expected outcomes. Block before side effects if no actionable request is provided. When correction feedback is present, fix the diagnosed defect without altering the user's underlying intent.

## Execution

1. **Collect and load shared task semantics and planning skills.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class planning
   uv run --project ~/.config/opencode/scripts/python collect-skills --class documentation
   ```

   Capture stdout as JSON arrays. Block on non-zero exit.
   - Load `task-contract` via the `skill` tool (reconciled against the `documentation` collector result) and consult `task-contract -> reference/slicing-and-granularity.md`, `task-contract -> reference/contracts-and-handoffs.md`, and `task-contract -> reference/skill-assignment.md` for all slicing, contract, and skill-assignment rules.
   - Select every materially relevant `class: planning` skill from the `planning` collector result and load each via the `skill` tool — reading `SKILL.md` does not substitute for loading it. Record loaded planning skill names in `planningContext.planningSkills` (empty only when none applies). Block on an absent winner, stale path, or load failure.

2. **Inspect the repository and any referenced plans before slicing.** Use `read`, `glob`, and `grep` to verify actual file paths, module boundaries, conventions, existing tests, and runnable verification commands.
   - If the request references an existing `.plans/<id>-<slug>/tasks.json` (or `PROPOSAL.md`), read it and treat it as a strong starting blueprint — re-verifying file paths, repository state, and current collector skills against reality rather than reinventing the breakdown from scratch or blindly copying stale paths.

3. **Design cohesive, verifiable task slices.** Apply loaded `class: planning` domain boundaries and `task-contract` (`slicing-and-granularity.md`, `contracts-and-handoffs.md`, `traceability.md`) to draft the canonical packet without `skills`:
   - Choose an author-selected lowercase kebab-case `slug` and write a concise `summary`.
   - Populate `planningContext` (`planningSkills`, explicit `assumptions`, and `sharedContracts`).
   - Draft ordered `tasks[]` with stable `taskId`, single concrete `purpose`, grounded `context` (with explicit non-goals), concrete `contracts`, starting `filesToRead`, suggested `filesToWrite`, numbered `executionInstructions` (1–10 steps), runnable local `verification`, exact `expectedOutput`, and explicit `dependencies` (`{ taskId, handoff }`).

4. **Collect operation skills and assign `skills[]`.** Run:

   ```bash
   uv run --project ~/.config/opencode/scripts/python collect-skills --class operation
   ```

   Block on non-zero exit. Using the `operation` collector output and the `documentation` collector output from step 1, follow `task-contract -> reference/skill-assignment.md` to populate each task's flat `skills` array with exactly one `class: operation` owner plus zero to three materially relevant `class: documentation` skills.

5. **Publish atomically.** Write the complete canonical root JSON to a temporary file via `mktemp "${TMPDIR:-/tmp}/opencode-breakdown.XXXXXX.json"` and publish from the workspace root:

   ```bash
   uv run --project ~/.config/opencode/scripts/python init-task-packet \
     --output-dir .tasks < "$DRAFT_PATH" || status=$?
   rm -f -- "$DRAFT_PATH" || status=2
   exit "${status:-0}"
   ```

   Capture the printed workspace-relative path as `PUBLISHED_PATH`. Block on non-zero exit.

6. **Validate structure.** Run from the workspace root:

   ```bash
   uv run --project ~/.config/opencode/scripts/python validate-task-structure \
     --state-file "$PUBLISHED_PATH" \
     --schema ~/.config/opencode/schemas/task-packet.schema.json \
     --auto-fix
   ```

   - Exit `0` without `"fixed": true` → done.
   - Exit `0` with `"fixed": true` → reread `$PUBLISHED_PATH`, confirm each task still has one `operation` owner plus zero to three `documentation` skills, and re-run validation to confirm clean exit.
   - Exit `1` or `2` → diagnose the structural error, fix the JSON, and re-validate (block if unrecoverable).

## Output Contract

Return the hybrid report conforming to `~/.config/opencode/schemas/worker-result.schema.json`:

- In the fenced `json` envelope: set `skillsLoaded.owner` to `"breakdown-tasks"`, list loaded planning skills in `skillsLoaded.planning`, list `"task-contract"` (and any other loaded documentation skills) in `skillsLoaded.documentation`, record the created `.tasks/*.json` file in `fileChanges`, and record `validate-task-structure` output in `verification`.
- Under `## Deliverable`: output **only** the relative `.tasks/<timestamp>-<slug>.json` path (plain text, no backticks or commentary), or `None` when `status` is `"BLOCKED"`.

## Gotchas & Guardrails

- **Run from the workspace root:** Always pass `--project ~/.config/opencode/scripts/python` so `.tasks/` resolves inside the target repository, not inside `~/.config/opencode`.
- **Never fabricate timestamps:** `init-task-packet` generates the epoch-millisecond prefix automatically from `slug`.
- **Keep planning skills out of `skills[]`:** Loaded `class: planning` skills inform decomposition and appear in `planningContext.planningSkills` and `skillsLoaded.planning`, never in any task's `skills` array.
- **Fail closed:** Never publish partial output, never hide collector/load failures behind `generic-executor`, and never invent repository paths without inspecting the repo.
